from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from monitor.models import Endpoint


class ViewTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", password="sample-pass-123")
        self.other = User.objects.create_user("other", password="sample-pass-123")
        self.endpoint = Endpoint.objects.create(owner=self.owner, name="Users API", url="https://example.com/")

    def test_login_required(self):
        response = self.client.get(reverse("dashboard"))
        self.assertRedirects(response, "/login/?next=/")

    def test_wrong_password_message(self):
        response = self.client.post(reverse("login"), {"username": "owner", "password": "no"})
        self.assertContains(response, "Invalid username or password")

    def test_other_user_cannot_reach_my_endpoint(self):
        self.client.force_login(self.other)
        for name in ["endpoint_edit", "endpoint_delete", "endpoint_history"]:
            self.assertEqual(self.client.get(reverse(name, args=[self.endpoint.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("endpoint_run", args=[self.endpoint.pk])).status_code, 404)

    def test_add_edit_delete(self):
        self.client.force_login(self.owner)
        data = {"name": "New", "url": "https://example.org/", "expected_status": 200,
                "max_response_ms": 2000, "required_field": ""}
        self.client.post(reverse("endpoint_add"), data)
        new = Endpoint.objects.get(name="New")
        self.client.post(reverse("endpoint_edit", args=[new.pk]), {**data, "name": "Renamed"})
        new.refresh_from_db()
        self.assertEqual(new.name, "Renamed")
        self.client.post(reverse("endpoint_delete", args=[new.pk]))
        self.assertFalse(Endpoint.objects.filter(pk=new.pk).exists())

    def test_invalid_url_and_values_rejected(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse("endpoint_add"), {
            "name": "Bad", "url": "not a url", "expected_status": 700, "max_response_ms": 0})
        self.assertContains(response, "Invalid URL")
        self.assertEqual(Endpoint.objects.count(), 1)

    def test_pages_open(self):
        self.client.force_login(self.owner)
        for url in [reverse("dashboard"), reverse("endpoint_list"), reverse("endpoint_add"),
                    reverse("endpoint_history", args=[self.endpoint.pk])]:
            self.assertEqual(self.client.get(url).status_code, 200)
