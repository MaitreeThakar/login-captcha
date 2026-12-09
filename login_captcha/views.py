import logging

from django.conf import settings
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .mobile import normalize_mobile
from .otp import create_otp, check_otp
from .accounts import clean_identifier, find_user



from django.core.cache import cache
from django.http import JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_http_methods




log = logging.getLogger(__name__)


class SendOtpView(APIView):
    authentication_classes = []  # user is not logged in yet
    permission_classes = [AllowAny]

    def post(self, request):
        mobile = normalize_mobile(request.data.get("mobile_number"))
        if not mobile:
            return Response({"error_code": "invalid-mobile"}, status=400)
        code = create_otp(mobile)
        if code is None:
            return Response({"error_code": "otp-rate-limited"}, status=429)
        if settings.DEBUG:  # development only
            log.warning("[OTP] %s -> %s", mobile, code)
        return Response({"sent": True})


GENERIC_MESSAGE = "If an account exists, an OTP has been sent."

class SendLoginOtpView(APIView):
    authentication_classes = []  # user is not logged in yet
    permission_classes = [AllowAny]

    def post(self, request):
        kind, target = clean_identifier(request.data.get("identifier"))
        if not kind:
            return Response({"error_code": "invalid-identifier"}, status=400)
        # Same limits for every target, so the answer reveals nothing.
        code = create_otp(target, "login")
        if code is None:
            return Response({"error_code": "otp-rate-limited"}, status=429)
        # Only a real account gets a code "sent"; there is no provider yet.
        if find_user(kind, target) and settings.DEBUG:
            log.warning("[OTP] login %s %s -> %s", kind, target, code)
        return Response({"message": GENERIC_MESSAGE})


'''
The frontend sends an identifier, OTP and CAPTCHA token. 
This API verifies them and, if everything is correct, logs the user into Open edX.
'''



LOGIN_FAIL_LIMIT = 5
LOGIN_FAIL_TTL = 300


def _login_error(code, message, status=400):
    return JsonResponse({"success": False, "error_code": code, "value": message}, status=status)


'''
@ensure_csrf_cookie
@require_http_methods(["POST"])
def verify_login_otp(request):
    # Verify CAPTCHA
    # Find user
    # Verify OTP
    # Create session
    # Return response
'''

@ensure_csrf_cookie
@require_http_methods(["POST"])
def verify_login_otp(request):
    """Check CAPTCHA and OTP, then log the user in the way the password login does."""
    from common.djangoapps.student.helpers import get_next_url_for_login_page, get_redirect_url_with_host
    from common.djangoapps.student.models import LoginFailures
    from openedx.core.djangoapps.safe_sessions.middleware import mark_user_change_as_expected
    from openedx.core.djangoapps.user_authn.cookies import set_logged_in_cookies
    from openedx.core.djangoapps.user_authn.toggles import (
        is_require_third_party_auth_enabled,
        should_redirect_to_authn_microfrontend,
    )
    from openedx.core.djangoapps.user_authn.views.login import (
        _handle_successful_authentication_and_login,
        enterprise_selection_page,
    )

    if is_require_third_party_auth_enabled():
        return _login_error("third-party-auth-required", "Please sign in with your organization account.", 403)

    generic = ("otp-login-failed", "Invalid or expired OTP.")
    kind, target = clean_identifier(request.POST.get("identifier"))
    if not kind:
        return _login_error(*generic)

    user = find_user(kind, target)
    # Wrong guesses are counted per account (or per target if there is no account).
    fail_key = f"login_captcha:loginfail:{user.id if user else target}"
    if cache.get(fail_key, 0) >= LOGIN_FAIL_LIMIT:
        return _login_error("otp-rate-limited", "Too many attempts. Try again later.", 429)

    otp = str(request.POST.get("otp") or "").strip()
    locked_out = bool(user) and LoginFailures.is_feature_enabled() and LoginFailures.is_user_locked_out(user)
    if not user or locked_out or not check_otp(target, otp, "login"):
        cache.add(fail_key, 0, LOGIN_FAIL_TTL)
        cache.incr(fail_key)
        return _login_error(*generic)
    cache.delete(fail_key)

    user.backend = "django.contrib.auth.backends.AllowAllUsersModelBackend"
    _handle_successful_authentication_and_login(user, request)

    redirect_url = None
    if should_redirect_to_authn_microfrontend():
        next_url, root_url = get_next_url_for_login_page(request, include_host=True)
        redirect_url = get_redirect_url_with_host(root_url, enterprise_selection_page(request, user, next_url))

    response = JsonResponse({"success": True, "redirect_url": redirect_url})
    response = set_logged_in_cookies(request, response, user)
    mark_user_change_as_expected(user.id)
    return response