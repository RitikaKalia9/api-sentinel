from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from monitor import chart
from monitor.models import CheckResult, Endpoint


class ChartTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("demo", password="sample-pass-123")
        self.endpoint = Endpoint.objects.create(owner=self.user, name="a", url="https://example.com/")

    def add(self, passed, ms, reason=""):
        CheckResult.objects.create(
            endpoint=self.endpoint, passed=passed, response_ms=ms, failure_reason=reason)

    def build(self):
        return chart.build_chart(self.endpoint.results.all()[:100])

    def test_no_runs_gives_no_chart(self):
        self.assertIsNone(self.build())

    def test_oldest_is_first_and_tallest_is_the_slowest(self):
        self.add(True, 100)
        self.add(True, 200)
        first, second = self.build()["bars"]
        self.assertLess(first["x"], second["x"])
        self.assertEqual((first["height"], second["height"]), (90, 180))

    def test_failed_run_without_response_is_still_marked(self):
        self.add(False, None, "Request timed out")
        data = self.build()
        self.assertIsNone(data["highest"])
        self.assertFalse(data["bars"][0]["passed"])
        self.assertIn("no response", data["bars"][0]["label"])

    def test_history_page_draws_chart_with_a_cross_for_a_failure(self):
        self.add(True, 100)
        self.add(False, None, "Request timed out")
        self.client.force_login(self.user)
        response = self.client.get(reverse("endpoint_history", args=[self.endpoint.pk]))
        self.assertContains(response, "<svg")
        self.assertContains(response, "&times;</text>", count=1)
