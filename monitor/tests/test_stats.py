from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from monitor.models import CheckResult, Endpoint


class StatsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("demo", password="sample-pass-123")
        self.endpoint = Endpoint.objects.create(owner=self.user, name="a", url="https://example.com/")

    def add(self, passed, ms):
        CheckResult.objects.create(endpoint=self.endpoint, passed=passed, response_ms=ms)

    def test_no_runs(self):
        self.assertIsNone(self.endpoint.stats())

    def test_uptime_and_average(self):
        self.add(True, 100)
        self.add(True, 200)
        self.add(False, None)  # timeout: counts for uptime, not for the average
        self.assertEqual(self.endpoint.stats(), {"uptime": 66.7, "average_ms": 150})

    def test_no_response_at_all(self):
        self.add(False, None)
        self.assertEqual(self.endpoint.stats(), {"uptime": 0, "average_ms": None})

    def test_only_last_100_runs_count(self):
        self.add(False, 9000)  # oldest, must be ignored
        for _ in range(100):
            self.add(True, 50)
        self.assertEqual(self.endpoint.stats(), {"uptime": 100, "average_ms": 50})

    def test_list_page_shows_the_numbers(self):
        self.add(True, 120)
        self.add(False, 280)
        self.client.force_login(self.user)
        response = self.client.get(reverse("endpoint_list"))
        self.assertContains(response, "50%")
        self.assertContains(response, "200 ms")
