from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from monitor.models import CheckResult, Endpoint


class RunAllTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("demo", password="sample-pass-123")
        # A private address: the check fails at once, without any network.
        self.endpoint = Endpoint.objects.create(owner=self.user, name="a", url="http://127.0.0.1/")
        self.run_url = reverse("endpoint_run", args=[self.endpoint.pk])

    def post_for_json(self):
        return self.client.post(self.run_url, HTTP_ACCEPT="application/json")

    def test_json_answer_and_result_saved(self):
        self.client.force_login(self.user)
        self.assertEqual(
            self.post_for_json().json(),
            {"passed": False, "reason": "This address is not allowed"})
        self.assertEqual(self.endpoint.results.count(), 1)

    def test_other_user_cannot_run_it(self):
        self.client.force_login(User.objects.create_user("other", password="sample-pass-123"))
        self.assertEqual(self.post_for_json().status_code, 404)
        self.assertEqual(self.endpoint.results.count(), 0)

    def test_logged_out_cannot_run_it(self):
        self.assertEqual(self.post_for_json().status_code, 302)
        self.assertEqual(self.endpoint.results.count(), 0)

    def test_button_only_when_there_are_endpoints(self):
        self.client.force_login(self.user)
        self.assertContains(self.client.get(reverse("endpoint_list")), 'id="run-all"')
        self.endpoint.delete()
        self.assertNotContains(self.client.get(reverse("endpoint_list")), 'id="run-all"')


class DeletedWhileRunningTests(TestCase):
    def setUp(self):
        user = User.objects.create_user("demo", password="sample-pass-123")
        self.endpoint = Endpoint.objects.create(owner=user, name="x", url="https://example.com/")
        self.pk = self.endpoint.pk  # delete() clears endpoint.pk
        self.client.force_login(user)

    def run_and_delete(self, **headers):
        def delete_then_answer(url, expected_status):
            self.endpoint.delete()  # as if deleted in another tab
            return 200, b"{}", "identity"

        with patch("monitor.checker.fetch", delete_then_answer):
            return self.client.post(reverse("endpoint_run", args=[self.pk]), headers=headers)

    def test_run_button_goes_to_the_list_with_a_message(self):
        response = self.run_and_delete()
        self.assertRedirects(response, reverse("endpoint_list"), fetch_redirect_response=False)
        self.assertContains(self.client.get(response.url), "deleted while it was being checked")
        self.assertFalse(CheckResult.objects.exists())

    def test_run_all_gets_an_answer(self):
        response = self.run_and_delete(Accept="application/json")
        self.assertEqual(response.json(), {"deleted": True})
