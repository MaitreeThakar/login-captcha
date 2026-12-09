import secrets

from django.core.cache import cache
from django.utils.crypto import constant_time_compare, salted_hmac

OTP_TTL = 300          # code valid for 5 minutes
RESEND_WAIT = 60       # seconds between sends
MAX_SENDS = 5          # per target, per hour
MAX_ATTEMPTS = 5       # wrong guesses per code


def _key(kind, purpose, target):
    return f"login_captcha:otp:{purpose}:{kind}:{target}"


def _hash(purpose, target, code):
    return salted_hmac("login_captcha.otp", f"{purpose}:{target}:{code}").hexdigest()


def create_otp(target, purpose="signup"):
    """Return a new code, or None if this target is rate limited.

    target: normalized mobile number or lowercased email.
    purpose: "signup" or "login"; a code only works for its own purpose.
    """
    if not cache.add(_key("wait", purpose, target), 1, RESEND_WAIT):
        return None
    cache.add(_key("sends", purpose, target), 0, 3600)
    if cache.incr(_key("sends", purpose, target)) > MAX_SENDS:
        return None
    code = f"{secrets.randbelow(10**6):06d}" #random 6 digit code: 0 to 999999
    cache.set(_key("code", purpose, target), _hash(purpose, target, code), OTP_TTL)
    cache.set(_key("tries", purpose, target), 0, OTP_TTL)
    return code


def check_otp(target, code, purpose="signup"):
    """Return True if the code is right. A correct code is used up."""
    stored = cache.get(_key("code", purpose, target))
    if not stored:
        return False
    try:
        tries = cache.incr(_key("tries", purpose, target))
    except ValueError:  # expired
        return False
    if tries > MAX_ATTEMPTS:
        return False
    if not constant_time_compare(stored, _hash(purpose, target, str(code))):
        return False
    clear_otp(target, purpose)  # one use only
    return True


def clear_otp(target, purpose="signup"):
    cache.delete_many([_key("code", purpose, target), _key("tries", purpose, target)])