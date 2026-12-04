"""Models for login_captcha."""
from django.conf import settings
from django.db import models


class UserMobile(models.Model):
    """Mobile number collected at signup."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="mobile",
    )
    mobile_number = models.CharField(max_length=20,unique=True)

    def __str__(self):
        return f"{self.user_id}: {self.mobile_number}"