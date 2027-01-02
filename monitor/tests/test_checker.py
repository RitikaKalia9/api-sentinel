import gzip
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
        if self.path == "/moved":
            return self._send(301, b'{"id": 1}', {"Location": "/to-private"})
        if self.path == "/loop":
            return self._send(302, b"", {"Location": "/loop"})
        if self.path == "/text":
            return self._send(200, b"hello")
        if self.path == "/list":
            return self._send(200, b'[{"id": 1}]')
        if self.path == "/number":
            return self._send(200, b"5")
        if self.path == "/short":
            # Promises 100 bytes, sends 9, then closes the connection.
            self.send_response(200)
            self.send_header("Content-Length", "100")
            self.end_headers()
            self.wfile.write(b'{"id": 1}')
            return
        if self.path == "/gzip":
            return self._send(200, gzip.compress(b'{"id": 1}'), {"Content-Encoding": "gzip"})
        if self.path == "/identity":
            return self._send(200, b'{"id": 1}', {"Content-Encoding": "identity"})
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

    def test_expected_redirect_is_judged_not_followed(self):
        # /to-private redirects to a private address. It must not be followed.
        result = self.check("/to-private", expected_status=302)
        self.assertEqual((result.passed, result.status_code), (True, 302))

    def test_body_of_an_expected_redirect_is_checked(self):
        result = self.check("/moved", expected_status=301, required_field="id")
        self.assertEqual(result.failure_reason, "")

    def test_other_redirect_codes_are_still_followed_and_checked(self):
        # Expected 302, but the first reply is 301, so it is followed to /to-private.
        # That reply is the 302, so it is judged there.
        self.assertEqual(self.check("/moved", expected_status=302).status_code, 302)
        # Expected 307 never appears, so the private address is reached and blocked.
        result = self.check("/moved", expected_status=307)
        self.assertEqual(result.failure_reason, safety.NOT_ALLOWED)

    def test_too_large_response_has_a_clear_reason(self):
        # /ok sends 9 bytes: {"id": 1}
        with patch.object(checker, "MAX_BODY_BYTES", 8):
            result = self.check("/ok", required_field="id")
        self.assertEqual(result.failure_reason, "Response is too large")

    def test_response_of_exactly_the_limit_is_read(self):
        with patch.object(checker, "MAX_BODY_BYTES", 9):
            self.assertTrue(self.check("/ok", required_field="id").passed)

    def test_size_does_not_matter_without_a_required_field(self):
        with patch.object(checker, "MAX_BODY_BYTES", 8):
            self.assertTrue(self.check("/ok").passed)

    def test_json_that_is_not_an_object_says_so(self):
        for path in ["/list", "/number"]:
            with self.subTest(path):
                result = self.check(path, required_field="id")
                self.assertEqual(result.failure_reason, "JSON response must be an object")

    def test_list_is_fine_without_a_required_field(self):
        self.assertTrue(self.check("/list").passed)

    def test_response_shorter_than_content_length_fails(self):
        for field in ["", "id"]:
            with self.subTest(field=field):
                result = self.check("/short", required_field=field)
                self.assertEqual(result.failure_reason, "Response is incomplete")

    def test_our_own_size_limit_is_not_called_incomplete(self):
        # /ok is complete (9 bytes), but we stop reading after 6.
        with patch.object(checker, "MAX_BODY_BYTES", 5):
            self.assertTrue(self.check("/ok").passed)
            result = self.check("/ok", required_field="id")
        self.assertEqual(result.failure_reason, "Response is too large")

    def test_compressed_response_says_the_encoding_is_unsupported(self):
        result = self.check("/gzip", required_field="id")
        self.assertEqual(result.failure_reason, "Unsupported content encoding: gzip")

    def test_identity_encoding_is_normal(self):
        self.assertTrue(self.check("/identity", required_field="id").passed)

    def test_encoding_does_not_matter_without_a_required_field(self):
        self.assertTrue(self.check("/gzip").passed)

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
