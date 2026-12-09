from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.validators import validate_email

from .mobile import normalize_mobile
from .models import UserMobile


def clean_identifier(raw):
    """Return ("email", value), ("mobile", value) or (None, None)."""
    value = str(raw or "").strip()
    if "@" in value:
        try:
            validate_email(value)
        except ValidationError:
            return None, None
        return "email", value.lower()
    mobile = normalize_mobile(value)
    if mobile:
        return "mobile", mobile
    return None, None


def find_user(kind, target):
    """Return the active user for this email or mobile number, or None."""
    if kind == "email":
        user = get_user_model().objects.filter(email__iexact=target).first()
    else:
        record = UserMobile.objects.select_related("user").filter(mobile_number=target).first()
        user = record.user if record else None
    if user and user.is_active:
        return user
    return None