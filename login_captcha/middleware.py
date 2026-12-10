"""Middleware that checks the CAPTCHA on login requests."""
import logging

from django.http import JsonResponse
from django.conf import settings
from .pipeline import MESSAGES, verify_captcha

log = logging.getLogger(__name__)

#Found from : openedx-platform/openedx/core/djangoapps/user_authn/urls_common.py
LOGIN_URL_NAMES = {"login_api", "user_api_login_session", "user_api_login_session_legacy", "verify_login_otp"}
PASSWORD_LOGIN_URL_NAMES = {
    "login_api",
    "user_api_login_session",
    "user_api_login_session_legacy",
}

'''
When Django processes a request:
1. It calls __call__() to execute your middleware.
2. During request processing, Django checks whether your middleware has a process_view() method.
3. If it exists, Django calls it after URL resolution but before executing the view.
4. If it returns None, Django continues to the view.
5. If it returns an HTTP response, Django skips the view and returns that response.
'''


class LoginCaptchaMiddleware:
    """Rejects login POSTs without a valid CAPTCHA, before the login view looks up the user."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs): #Django's predefined hook before view execution.
        match = request.resolver_match

        if request.method != "POST" or match is None or match.url_name not in LOGIN_URL_NAMES:
            return None

        if (settings.LOGIN_CAPTCHA_BLOCK_PASSWORD_LOGIN 
            and match.url_name in PASSWORD_LOGIN_URL_NAMES
        ):
            return JsonResponse(
                {
                    "success": False,
                    "error": "Password login is disabled.",
                },
                status=403,
            )

        status = verify_captcha(request.POST.get("captcha_token"))
        if status == "ok":
            log.info("[CAPTCHA] login token verified")
            return None

        message, code = MESSAGES[status]
        return JsonResponse({"success": False, "value": message, "error_code": code}, status=400)
