"""Limits failed logins, then makes the visitor wait 15 minutes.

Two limits: 5 wrong tries for one username from one IP address, and 20 wrong
tries from one IP address over all usernames (someone trying many names).
It is a login "backend", so it covers both /login/ and /admin/.
"""
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.backends import ModelBackend
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from .models import LoginAttempt

MAX_FAILURES = 5  # one username from one IP address
MAX_FAILURES_PER_IP = 20  # all usernames from one IP address
LOCK_TIME = timedelta(minutes=15)
LOCKED_MESSAGE = "Too many failed logins. Try again in 15 minutes."


def client_ip(request):
    # Behind a proxy, REMOTE_ADDR is the proxy. Only trust a header that the
    # host is known to set itself (see CLIENT_IP_HEADER in settings).
    header = settings.CLIENT_IP_HEADER
    address = request.META.get(header) if header else None
    return (address or request.META.get("REMOTE_ADDR", ""))[:45]


def attempt_key(request, username):
    return {"username": username.lower()[:150], "ip": client_ip(request)}


def is_locked(request, username):
    key = attempt_key(request, username)
    recent = LoginAttempt.objects.filter(
        ip=key["ip"], last_failure__gt=timezone.now() - LOCK_TIME)
    if recent.filter(username=key["username"], failures__gte=MAX_FAILURES).exists():
        return True
    total = recent.aggregate(total=Sum("failures"))["total"] or 0
    return total >= MAX_FAILURES_PER_IP


def record_failure(request, username):
    now = timezone.now()
    with transaction.atomic():
        attempt, _ = LoginAttempt.objects.select_for_update().get_or_create(
            **attempt_key(request, username), defaults={"last_failure": now})
        if now - attempt.last_failure >= LOCK_TIME:
            attempt.failures = 0  # old failures are forgotten
        attempt.failures += 1
        attempt.last_failure = now
        attempt.save()


class LimitedLoginBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        if request is None or username is None or password is None:
            return super().authenticate(request, username, password, **kwargs)
        if is_locked(request, username):
            raise PermissionDenied  # the password is not even checked
        user = super().authenticate(request, username, password, **kwargs)
        if user is None:
            record_failure(request, username)
        else:
            LoginAttempt.objects.filter(**attempt_key(request, username)).delete()
        return user
