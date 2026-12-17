import re
from datetime import date, datetime
from urllib.parse import urlsplit


EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
GST_REGEX = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$")


def is_valid_email(email: str) -> bool:
    if not email:
        return False
    return bool(EMAIL_REGEX.match(email.strip()))


def validate_password(password: str):
    """Return (is_valid, error_message) for user password rules."""
    if not password or len(password) < 6:
        return False, "Password must be at least 6 characters long."
    return True, None


def parse_positive_int(raw_value, field_name: str = "Quantity"):
    """Parse an integer > 0, returning (value, error_message)."""
    try:
        val = int(str(raw_value).strip())
    except (TypeError, ValueError):
        return None, f"{field_name} must be a valid whole number."
    if val <= 0:
        return None, f"{field_name} must be greater than zero."
    return val, None


def parse_non_negative_int(raw_value, field_name: str = "Quantity"):
    """Parse an integer >= 0, returning (value, error_message)."""
    try:
        val = int(str(raw_value).strip())
    except (TypeError, ValueError):
        return None, f"{field_name} must be a valid whole number."
    if val < 0:
        return None, f"{field_name} cannot be negative."
    return val, None


def parse_positive_float(raw_value, field_name: str = "Price"):
    """Parse a float > 0, returning (value, error_message)."""
    try:
        val = float(str(raw_value).strip())
    except (TypeError, ValueError):
        return None, f"{field_name} must be a valid number."
    if val <= 0:
        return None, f"{field_name} must be greater than zero."
    return round(val, 2), None


def parse_optional_float(raw_value, field_name: str = "Amount"):
    """Parse an optional non-negative float."""
    if raw_value is None or str(raw_value).strip() == "":
        return None, None
    try:
        val = float(str(raw_value).strip())
    except (TypeError, ValueError):
        return None, f"{field_name} must be a valid number."
    if val < 0:
        return None, f"{field_name} cannot be negative."
    return round(val, 2), None


def parse_optional_date(raw_value, field_name: str = "Date"):
    """Parse YYYY-MM-DD optional date string."""
    if raw_value is None or str(raw_value).strip() == "":
        return None, None
    try:
        parsed = datetime.strptime(str(raw_value).strip(), "%Y-%m-%d").date()
        return parsed, None
    except ValueError:
        return None, f"{field_name} must follow YYYY-MM-DD format."


def is_valid_gst(gst_number: str) -> bool:
    """Validate optional GSTIN or international tax registration code cleanly."""
    if not gst_number:
        return True
    cleaned = gst_number.strip().upper()
    if GST_REGEX.match(cleaned):
        return True
    # Allow alphanumeric business registration IDs (6-20 chars) for international B2B
    return bool(re.match(r"^[A-Z0-9-]{6,20}$", cleaned))



def is_safe_redirect_url(target: str | None) -> bool:
    """Allow only relative internal application paths without netloc or control chars."""
    if not target or not isinstance(target, str):
        return False
    cleaned = target.strip()
    if not cleaned.startswith("/") or cleaned.startswith("//") or "\\" in cleaned:
        return False
    if any(ord(ch) < 32 for ch in cleaned):
        return False
    parsed = urlsplit(cleaned)
    return parsed.scheme == "" and parsed.netloc == ""



def is_valid_phone_number(raw: str | None) -> bool:
    """Validate optional business contact phone numbers (7 to 15 digits)."""
    if not raw or not raw.strip():
        return False
    digits = re.sub(r"[\s+\-()]", "", raw)
    return digits.isdigit() and 7 <= len(digits) <= 15



def is_valid_price_range(min_price, max_price) -> bool:
    """Return True when price range endpoints are numeric and logically ordered."""
    try:
        lo = float(min_price) if min_price is not None else 0.0
        hi = float(max_price) if max_price is not None else float("inf")
    except (TypeError, ValueError):
        return False
    return lo >= 0.0 and hi >= lo
