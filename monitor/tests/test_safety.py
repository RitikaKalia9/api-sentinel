from unittest.mock import patch

from django.test import SimpleTestCase

from monitor import safety


class SafetyTests(SimpleTestCase):
    def test_private_and_local_addresses_are_blocked(self):
        for url in [
            "http://127.0.0.1/", "http://localhost/", "http://10.0.0.5/",
            "http://172.16.0.1/", "http://192.168.1.1/", "http://169.254.169.254/",
            "http://0.0.0.0/", "http://[::1]/", "http://[::ffff:127.0.0.1]/",
        ]:
            with self.subTest(url=url), self.assertRaisesMessage(safety.UnsafeURL, safety.NOT_ALLOWED):
                safety.resolve(url)

    def test_invalid_urls(self):
        for url in ["abc", "ftp://example.com", "http://", "http://example.com:99999", "http://a:b@example.com"]:
            with self.subTest(url=url), self.assertRaisesMessage(safety.UnsafeURL, safety.INVALID_URL):
                safety.resolve(url)

    def test_domain_pointing_to_private_address_is_blocked(self):
        answer = [(2, 1, 6, "", ("127.0.0.1", 80))]
        with patch("socket.getaddrinfo", return_value=answer):
            with self.assertRaisesMessage(safety.UnsafeURL, safety.NOT_ALLOWED):
                safety.resolve("http://looks-normal.example/")

    def test_public_address_is_allowed(self):
        answer = [(2, 1, 6, "", ("93.184.216.34", 80))]
        with patch("socket.getaddrinfo", return_value=answer):
            self.assertEqual(safety.resolve("http://example.com/")[3], "93.184.216.34")
