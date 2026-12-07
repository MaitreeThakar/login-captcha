import secrets

from django.core.cache import cache
from django.utils.crypto import constant_time_compare, salted_hmac

OTP_TTL = 300          # code valid for 5 minutes
RESEND_WAIT = 60       # seconds between sends
MAX_SENDS = 5          # per number, per hour
MAX_ATTEMPTS = 5       # wrong guesses per code


def _key(kind, mobile):
    return f"login_captcha:otp:{kind}:{mobile}"


def _hash(mobile, code):
    return salted_hmac("login_captcha.otp", f"{mobile}:{code}").hexdigest() #uses Django's SECRET_KEY by default


def create_otp(mobile):
    """Return a new code, or None if the number is rate limited."""
    if not cache.add(_key("wait", mobile), 1, RESEND_WAIT):
        return None
    cache.add(_key("sends", mobile), 0, 3600)
    if cache.incr(_key("sends", mobile)) > MAX_SENDS:
        return None
    code = f"{secrets.randbelow(10**6):06d}" #gives us a range of one million possible numbers.(0 to 999999)
    cache.set(_key("code", mobile), _hash(mobile, code), OTP_TTL)
    cache.set(_key("tries", mobile), 0, OTP_TTL)
    return code


def check_otp(mobile, code):
    """Return True if the code is right. A correct code is used up."""
    stored = cache.get(_key("code", mobile))
    if not stored:
        return False
    try:
        tries = cache.incr(_key("tries", mobile))
    except ValueError:  # expired
        return False
    if tries > MAX_ATTEMPTS:
        return False
    if not constant_time_compare(stored, _hash(mobile, str(code))):
        return False
    clear_otp(mobile)  # one use only
    return True


def clear_otp(mobile):
    cache.delete_many([_key("code", mobile), _key("tries", mobile)])