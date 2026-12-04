from django.contrib import admin
from .models import UserMobile


@admin.register(UserMobile)
class UserMobileAdmin(admin.ModelAdmin):
    """
    Admin configuration for UserMobile.
    """
    list_display = ('user', 'mobile_number')
    search_fields = ('user__username', 'mobile_number')