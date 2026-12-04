"""Forms for login_captcha."""
import re

from django import forms

from .models import UserMobile

# Optional +91, 91 or 0 prefix, then 10 digits starting with 6-9.
INDIAN_MOBILE = re.compile(r"(?:\+?91|0)?([6-9]\d{9})")


class UserMobileForm(forms.ModelForm):
    """Adds a mobile number field to the signup form."""

    class Meta:
        model = UserMobile
        fields = ["mobile_number"]

    def clean_mobile_number(self):
        value = re.sub(r"[ \-]", "", self.cleaned_data["mobile_number"])
        match = INDIAN_MOBILE.fullmatch(value)
        if not match:
            raise forms.ValidationError(
                "Enter a valid Indian mobile number, for example 9876543210 or +919876543210."
            )
        return "+91" + match.group(1)