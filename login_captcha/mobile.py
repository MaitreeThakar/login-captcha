import re

# Optional +91, 91 or 0 prefix, then 10 digits starting with 6-9.
INDIAN_MOBILE = re.compile(r"(?:\+91|91|0)?([6-9][0-9]{9})")


def normalize_mobile(raw):
    """Return +91XXXXXXXXXX, or None if invalid."""
    value = re.sub(r"[\s-]", "", str(raw or ""))
    match = INDIAN_MOBILE.fullmatch(value)
    return f"+91{match.group(1)}" if match else None