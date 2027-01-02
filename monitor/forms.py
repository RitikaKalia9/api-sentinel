from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator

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


class EndpointForm(forms.ModelForm):
    class Meta:
        model = Endpoint
        fields = ["name", "url", "expected_status", "max_response_ms", "required_field"]

    def clean_url(self):
        url = self.cleaned_data["url"]
        try:
            URLValidator(schemes=["http", "https"])(url)
        except ValidationError:
            raise ValidationError("Invalid URL")
        return url
