import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
from urllib.parse import urlsplit

from django.contrib.auth.models import User
from django.test import TestCase

from monitor import checker, safety
from monitor.models import Endpoint

real_resolve = safety.resolve


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/slow":
            time.sleep(1.5)
        if self.path == "/to-private":
            return self._send(302, b"", {"Location": "http://192.168.0.1/"})
        if self.path == "/loop":
            return self._send(302, b"", {"Location": "/loop"})
        if self.path == "/text":
            return self._send(200, b"hello")
        if self.path == "/error":
            return self._send(500, b"{}")
        self._send(200, b'{"id": 1}')

    def _send(self, status, body, headers=None):
        try:
            self.send_response(status)
            for key, value in (headers or {}).items():
                self.send_header(key, value)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except OSError:
            pass

    def log_message(self, *args):
        pass


def test_resolve(url):
    """Only for tests: let the local test server be called."""
    parts = urlsplit(url)
    if parts.hostname == "test.local":
        return parts, "test.local", parts.port, "127.0.0.1"
    return real_resolve(url)


class CheckerTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://test.local:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        super().tearDownClass()

    def setUp(self):
        self.user = User.objects.create_user("demo", password="sample-pass-123")
        patcher = patch("monitor.safety.resolve", test_resolve)
        patcher.start()
        self.addCleanup(patcher.stop)

    def check(self, path, **extra):
        endpoint = Endpoint.objects.create(owner=self.user, name=path, url=self.base + path, **extra)
        return checker.run_check(endpoint)

    def test_pass(self):
        self.assertTrue(self.check("/ok", required_field="id").passed)

    def test_failure_reasons(self):
        self.assertEqual(self.check("/error").failure_reason, "Expected status 200, got 500")
        self.assertEqual(self.check("/ok", required_field="name").failure_reason, "Missing field: name")
        self.assertEqual(self.check("/text", required_field="id").failure_reason, "Response is not valid JSON")

    def test_timeout(self):
        with patch.object(checker, "TIMEOUT_SECONDS", 0.5):
            self.assertEqual(self.check("/slow").failure_reason, "Request timed out")

    def test_redirect_to_private_address_is_blocked(self):
        self.assertEqual(self.check("/to-private").failure_reason, safety.NOT_ALLOWED)

    def test_redirect_loop_stops(self):
        self.assertEqual(self.check("/loop").failure_reason, "Too many redirects")

    def test_unreachable_server(self):
        endpoint = Endpoint.objects.create(owner=self.user, name="x", url="http://test.local:1/")
        self.assertEqual(checker.run_check(endpoint).failure_reason, safety.UNREACHABLE)

    def test_flag_after_three_failures_and_reset_on_pass(self):
        endpoint = Endpoint.objects.create(owner=self.user, name="f", url=self.base + "/error")
        for expected in [False, False, True]:
            checker.run_check(endpoint)
            endpoint.refresh_from_db()
            self.assertEqual(endpoint.is_flagged, expected)
        endpoint.url = self.base + "/ok"
        checker.run_check(endpoint)
        endpoint.refresh_from_db()
        self.assertEqual((endpoint.failure_count, endpoint.is_flagged), (0, False))
