"""
login_captcha Django application initialization.
"""

from django.apps import AppConfig


class LoginCaptchaConfig(AppConfig):
    """
    Configuration for the login_captcha Django application.
    """

    name = 'login_captcha'
    
    plugin_app = {
        "settings_config": {
            "lms.djangoapp": {
                "production": {"relative_path": "settings.production"},
            },
        },
    }
