"""Pipeline steps for CAPTCHA checks."""
import logging

import requests
from django.conf import settings
from openedx_filters import PipelineStep
from openedx_filters.learning.filters import StudentRegistrationRequested


from .mobile import normalize_mobile
from .otp import check_otp

log = logging.getLogger(__name__)

VERIFY_URL = "https://www.google.com/recaptcha/api/siteverify"


def verify_captcha(token):
    """Return 'ok', 'missing', 'failed' or 'unavailable'."""
    token = (token or "").strip()
    if not token:
        return "missing"

    secret = getattr(settings, "LOGIN_CAPTCHA_SECRET_KEY", "")
    if not secret:
        log.error("[CAPTCHA] secret key is not configured")
        return "unavailable"

    try:
        result = requests.post(
            VERIFY_URL, data={"secret": secret, "response": token}, timeout=5,
        ).json()
    except (requests.RequestException, ValueError):
        log.exception("[CAPTCHA] could not reach Google")
        return "unavailable"

    if not result.get("success"):
        log.warning("[CAPTCHA] verification failed: %s", result.get("error-codes"))
        return "failed"
    return "ok"


MESSAGES = {
    "missing": ("Please complete the CAPTCHA.", "captcha-required"),
    "failed": ("CAPTCHA verification failed.", "captcha-failed"),
    "unavailable": ("CAPTCHA is unavailable.", "captcha-unavailable"),
}


class RegistrationCaptchaStep(PipelineStep):
    """Runs on StudentRegistrationRequested."""

    def run_filter(self, form_data, *args, **kwargs):
        status = verify_captcha(form_data.get("captcha_token"))
        if status == "ok":
            log.info("[CAPTCHA] registration token verified")
            mobile = normalize_mobile(form_data.get("mobile_number"))
            code = str(form_data.get("otp") or "").strip()
            if not mobile or not check_otp(mobile, code):
                raise StudentRegistrationRequested.PreventRegistration(
                    "Invalid or expired OTP.",
                    status_code=400,
                    error_code="otp-invalid",
                )
            return {}
        
        message, code = MESSAGES[status]
        
        raise StudentRegistrationRequested.PreventRegistration(
            message, status_code=503 if status == "unavailable" else 400, error_code=code,
        )