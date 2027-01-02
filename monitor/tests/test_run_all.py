from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from monitor.models import Endpoint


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
