"""Forms for login_captcha."""
from django import forms

from .mobile import normalize_mobile
from .models import UserMobile


class UserMobileForm(forms.ModelForm):
    """Adds a mobile number field to the signup form."""

    class Meta:
        model = UserMobile
        fields = ["mobile_number"]

    def clean_mobile_number(self):
        mobile = normalize_mobile(self.cleaned_data["mobile_number"])
        if not mobile:
            raise forms.ValidationError(
                "Enter a valid Indian mobile number, for example 9876543210 or +919876543210."
            )
        return mobile