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


class MaxResponseTimeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("demo", password="sample-pass-123")
        self.client.force_login(self.user)

    def data(self, max_ms, name="a"):
        return {"name": name, "url": "https://example.com/", "expected_status": 200,
                "max_response_ms": max_ms, "required_field": ""}

    def test_10000_is_accepted(self):
        self.client.post(reverse("endpoint_add"), self.data(10000))
        self.assertEqual(Endpoint.objects.get().max_response_ms, 10000)

    def test_more_than_10000_is_rejected(self):
        response = self.client.post(reverse("endpoint_add"), self.data(10001))
        self.assertContains(response, "cannot be more than 10000")
        self.assertFalse(Endpoint.objects.exists())

    def test_form_explains_the_limit(self):
        self.assertContains(self.client.get(reverse("endpoint_add")), "stops after 10 seconds")

    def test_old_larger_value_must_be_lowered_when_editing(self):
        endpoint = Endpoint.objects.create(
            owner=self.user, name="old", url="https://example.com/", max_response_ms=20000)
        edit = reverse("endpoint_edit", args=[endpoint.pk])
        self.client.post(edit, self.data(20000, name="new"))
        endpoint.refresh_from_db()
        self.assertEqual((endpoint.name, endpoint.max_response_ms), ("old", 20000))
