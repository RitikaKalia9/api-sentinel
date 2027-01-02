from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

FLAG_AFTER = 3  # failures in a row
STATS_RUNS = 100  # uptime and average use this many latest runs


class Endpoint(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    url = models.CharField("URL", max_length=500)
    expected_status = models.PositiveIntegerField(
        "Expected status code",
        default=200,
        validators=[MinValueValidator(100), MaxValueValidator(599)],
    )
    max_response_ms = models.PositiveIntegerField(
        "Max response time (ms)", default=2000, validators=[MinValueValidator(1)]
    )
    required_field = models.CharField("Required JSON field", max_length=100, blank=True)
    failure_count = models.PositiveIntegerField(default=0)
    is_flagged = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def latest_result(self):
        return self.results.first()

    def health(self):
        """Health is worked out, not stored."""
        if self.is_flagged:
            return "Flagged"
        latest = self.latest_result()
        if latest is None:
            return "Not checked"
        return "Passing" if latest.passed else "Failing"

    def stats(self):
        """Uptime and average response time of the latest runs, or None."""
        runs = list(self.results.all()[:STATS_RUNS])
        if not runs:
            return None
        passed = sum(1 for run in runs if run.passed)
        # Runs with no response (timeout, blocked) have no time to average.
        times = [run.response_ms for run in runs if run.response_ms is not None]
        return {
            "uptime": round(passed * 100 / len(runs), 1),
            "average_ms": round(sum(times) / len(times)) if times else None,
        }


class CheckResult(models.Model):
    endpoint = models.ForeignKey(Endpoint, on_delete=models.CASCADE, related_name="results")
    checked_at = models.DateTimeField(auto_now_add=True)
    passed = models.BooleanField()
    status_code = models.PositiveIntegerField(null=True, blank=True)
    response_ms = models.PositiveIntegerField(null=True, blank=True)
    failure_reason = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-checked_at", "-id"]


class LoginAttempt(models.Model):
    """Failed logins for one username from one IP address."""

    username = models.CharField(max_length=150)
    ip = models.CharField(max_length=45)
    failures = models.PositiveIntegerField(default=0)
    last_failure = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["username", "ip"], name="one_row_per_user_and_ip")
        ]
