"""Sends the GET request and decides pass or fail."""
import http.client
import json
import socket
import ssl
import threading
import time
from urllib.parse import quote, urljoin

from django.db import transaction

from . import safety
from .models import FLAG_AFTER, CheckResult, Endpoint

TIMEOUT_SECONDS = 10
MAX_REDIRECTS = 5
MAX_BODY_BYTES = 1_000_000
REDIRECT_CODES = (301, 302, 303, 307, 308)
TIMED_OUT = "Request timed out"


class CheckError(Exception):
    def __init__(self, reason, status=None):
        super().__init__(reason)
        self.reason = reason
        self.status = status


class PinnedHTTPConnection(http.client.HTTPConnection):
    """Connects to the IP address we already checked, not to a new DNS answer."""

    def __init__(self, host, port, ip, timeout):
        super().__init__(host, port, timeout=timeout)
        self.ip = ip

    def connect(self):
        self.sock = socket.create_connection((self.ip, self.port), self.timeout)


class PinnedHTTPSConnection(PinnedHTTPConnection):
    default_port = 443

    def connect(self):
        super().connect()
        context = ssl.create_default_context()
        self.sock = context.wrap_socket(self.sock, server_hostname=self.host)


def _cut(sock):
    try:
        sock.shutdown(socket.SHUT_RDWR)
    except OSError:
        pass


def _get_once(url, deadline, expected_status):
    """One GET request. Returns (status, location, body, encoding).

    location is set only when the redirect has to be followed.
    """
    parts, host, port, ip = safety.resolve(url)
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise CheckError(TIMED_OUT)

    kind = PinnedHTTPSConnection if parts.scheme == "https" else PinnedHTTPConnection
    connection = kind(host, port, ip, remaining)
    timer = None
    try:
        connection.connect()
        # Cut the connection at the deadline, even if data arrives very slowly.
        timer = threading.Timer(max(deadline - time.monotonic(), 0), _cut, [connection.sock])
        timer.start()
        path = quote(parts.path or "/", safe="/%:@!$&'()*+,;=-._~")
        if parts.query:
            path += "?" + quote(parts.query, safe="=&%/:?+,;@!$'()*-._~")
        connection.request("GET", path, headers={"User-Agent": "API-Sentinel", "Accept": "*/*"})
        response = connection.getresponse()
        location = None
        # A redirect is not followed if it is the status the user expects.
        if response.status in REDIRECT_CODES and response.status != expected_status:
            location = response.getheader("Location")
        body = b""
        if not location:
            # One byte more than the limit shows that the body is too large.
            body = response.read(MAX_BODY_BYTES + 1)
        if time.monotonic() >= deadline:
            raise CheckError(TIMED_OUT)
        # response.length is how many bytes of Content-Length are still missing.
        # If we stopped at our own size limit, missing bytes are expected.
        if not location and response.length and len(body) <= MAX_BODY_BYTES:
            raise CheckError("Response is incomplete")
        encoding = (response.getheader("Content-Encoding") or "identity").strip().lower()
        return response.status, location, body, encoding
    except (OSError, http.client.HTTPException, ValueError):
        if time.monotonic() >= deadline - 0.05:
            raise CheckError(TIMED_OUT)
        raise CheckError(safety.UNREACHABLE)
    finally:
        if timer:
            timer.cancel()
        connection.close()


def fetch(url, expected_status):
    """GET a URL, checking every redirect that is followed. Returns (status, body, encoding)."""
    deadline = time.monotonic() + TIMEOUT_SECONDS
    for _ in range(MAX_REDIRECTS + 1):
        status, location, body, encoding = _get_once(url, deadline, expected_status)
        if location:
            url = urljoin(url, location)
            continue
        return status, body, encoding
    raise CheckError("Too many redirects")


def judge(endpoint, status, elapsed_ms, body, encoding):
    """Return the failure reason, or an empty string if the check passed."""
    if status != endpoint.expected_status:
        return f"Expected status {endpoint.expected_status}, got {status}"
    if elapsed_ms > endpoint.max_response_ms:
        return f"Too slow: limit {endpoint.max_response_ms} ms, took {elapsed_ms} ms"
    if endpoint.required_field:
        if encoding != "identity":  # compressed: we do not unpack it
            return f"Unsupported content encoding: {encoding[:50]}"
        if len(body) > MAX_BODY_BYTES:
            return "Response is too large"
        try:
            data = json.loads(body)
        except (ValueError, RecursionError):
            return "Response is not valid JSON"
        if not isinstance(data, dict):  # a list, number or text has no fields
            return "JSON response must be an object"
        if endpoint.required_field not in data:
            return f"Missing field: {endpoint.required_field}"
    return ""


def run_check(endpoint):
    """Run one check, save the result and update the failure count.

    Returns None if the endpoint was deleted while it was being checked.
    """
    status = elapsed_ms = None
    start = time.monotonic()
    try:
        status, body, encoding = fetch(endpoint.url, endpoint.expected_status)
        elapsed_ms = round((time.monotonic() - start) * 1000)
        reason = judge(endpoint, status, elapsed_ms, body, encoding)
    except safety.UnsafeURL as error:
        reason = str(error)
    except CheckError as error:
        reason = error.reason

    with transaction.atomic():
        current = Endpoint.objects.select_for_update().filter(pk=endpoint.pk).first()
        if current is None:
            return None  # nothing left to save the result to
        current.failure_count = current.failure_count + 1 if reason else 0
        current.is_flagged = current.failure_count >= FLAG_AFTER
        current.save(update_fields=["failure_count", "is_flagged"])
        return CheckResult.objects.create(
            endpoint=current,
            passed=not reason,
            status_code=status,
            response_ms=elapsed_ms,
            failure_reason=reason,
        )
