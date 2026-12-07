import re


def normalize_mobile(raw):
    """Return +91XXXXXXXXXX, or None if invalid."""
    value = re.sub(r"[\s-]", "", str(raw or ""))
    match = re.fullmatch(r"(?:\+91|91|0)?([6-9][0-9]{9})", value)
    return f"+91{match.group(1)}" if match else None