from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator

from .checker import TIMEOUT_SECONDS
from .lockout import LOCKED_MESSAGE, is_locked
from .models import Endpoint


class LoginForm(AuthenticationForm):
    error_messages = {
        "invalid_login": "Invalid username or password",
        "inactive": "Invalid username or password",
    }

    def clean(self):
        username = self.cleaned_data.get("username")
        try:
            return super().clean()
        except ValidationError:
            if username and is_locked(self.request, username):
                raise ValidationError(LOCKED_MESSAGE)
            raise


# A check is stopped at the timeout, so a higher limit could never be used.
MAX_RESPONSE_MS = TIMEOUT_SECONDS * 1000


class EndpointForm(forms.ModelForm):
    class Meta:
        model = Endpoint
        fields = ["name", "url", "expected_status", "max_response_ms", "required_field"]
        help_texts = {
            "max_response_ms": f"Up to {MAX_RESPONSE_MS}. A check stops after "
                               f"{TIMEOUT_SECONDS} seconds, so a higher limit has no effect.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # The browser also stops a number that is too high.
        self.fields["max_response_ms"].widget.attrs["max"] = MAX_RESPONSE_MS

    def clean_max_response_ms(self):
        value = self.cleaned_data["max_response_ms"]
        if value > MAX_RESPONSE_MS:
            raise ValidationError(f"This cannot be more than {MAX_RESPONSE_MS}.")
        return value

    def clean_url(self):
        url = self.cleaned_data["url"]
        try:
            URLValidator(schemes=["http", "https"])(url)
        except ValidationError:
            raise ValidationError("Invalid URL")
        return url
