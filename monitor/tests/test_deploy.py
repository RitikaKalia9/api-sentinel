from django.contrib.auth.models import User
from django.test import Client, TestCase, override_settings

HOST = "sentinel.example.com"


@override_settings(
    ALLOWED_HOSTS=[HOST],
    SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO", "https"),
)
class BehindHttpsProxyTests(TestCase):
    """The host handles HTTPS and passes the request on to Django."""

    def setUp(self):
        User.objects.create_user("demo", password="sample-pass-123")
        self.client = Client(enforce_csrf_checks=True, HTTP_HOST=HOST,
                             HTTP_X_FORWARDED_PROTO="https")

    def log_in_from(self, origin):
        self.client.get("/login/")
        return self.client.post("/login/", {
            "username": "demo",
            "password": "sample-pass-123",
            "csrfmiddlewaretoken": self.client.cookies["csrftoken"].value,
        }, HTTP_ORIGIN=origin)

    def test_form_from_our_own_site_is_accepted(self):
        self.assertEqual(self.log_in_from(f"https://{HOST}").status_code, 302)

    def test_form_from_another_site_is_rejected(self):
        self.assertEqual(self.log_in_from("https://other.example.com").status_code, 403)
