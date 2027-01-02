from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from monitor.lockout import LOCKED_MESSAGE
from monitor.models import LoginAttempt

PASSWORD = "sample-pass-123"


class LockoutTests(TestCase):
    def setUp(self):
        User.objects.create_superuser("demo", "demo@example.com", PASSWORD)

    def login(self, password, username="demo", url=None, **extra):
        data = {"username": username, "password": password}
        return self.client.post(url or reverse("login"), data, **extra)

    def fail(self, times, **kwargs):
        for _ in range(times):
            response = self.login("wrong", **kwargs)
        return response

    def test_four_failures_still_allow_login(self):
        self.fail(4)
        self.assertEqual(self.login(PASSWORD).status_code, 302)
        self.assertFalse(LoginAttempt.objects.exists())  # success clears the count

    def test_locked_after_five_even_with_the_right_password(self):
        self.assertContains(self.fail(5), LOCKED_MESSAGE)
        self.assertContains(self.login(PASSWORD), LOCKED_MESSAGE)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_changing_capital_letters_does_not_reset_the_count(self):
        self.fail(5, username="DEMO")
        self.assertContains(self.login(PASSWORD), LOCKED_MESSAGE)

    def test_lock_ends_after_15_minutes(self):
        self.fail(5)
        attempt = LoginAttempt.objects.get()
        attempt.last_failure -= timedelta(minutes=16)
        attempt.save()
        self.assertEqual(self.login(PASSWORD).status_code, 302)

    def test_another_ip_is_not_locked(self):
        self.fail(5)
        self.assertEqual(self.login(PASSWORD, REMOTE_ADDR="203.0.113.9").status_code, 302)

    def test_admin_login_is_limited_too(self):
        self.fail(5, url="/admin/login/")
        self.login(PASSWORD, url="/admin/login/")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_forged_forwarded_header_does_not_reset_the_count(self):
        for number in range(5):
            self.login("wrong", HTTP_X_FORWARDED_FOR=f"198.51.100.{number}")
        self.assertContains(self.login(PASSWORD), LOCKED_MESSAGE)

    @override_settings(CLIENT_IP_HEADER="HTTP_CF_CONNECTING_IP")
    def test_uses_the_hosts_ip_header_when_set(self):
        self.fail(1, HTTP_CF_CONNECTING_IP="198.51.100.7")
        self.assertEqual(LoginAttempt.objects.get().ip, "198.51.100.7")
