import re
import secrets
import string
from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated, Any

from bson.decimal128 import Decimal128
from pydantic import BeforeValidator

BASE62_ALPHABET = string.ascii_letters + string.digits


def generate_code(prefix: str) -> str:
    random_str = secrets.token_hex(2)
    return f"{prefix}-{random_str}"


def convert_decimal128(v: Any) -> Any:
    """Converts BSON Decimal128 from MongoDB into a standard Python Decimal."""
    if isinstance(v, Decimal128):
        return v.to_decimal()
    return v


def get_current_time():
    return datetime.now(UTC)


def ensure_utc(dt: datetime | None) -> datetime:
    """Ensures a datetime is timezone-aware (UTC)."""
    if dt is None:
        return get_current_time()
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


def generate_public_id(prefix: str, length: int = 21) -> str:
    """
    Generates a cryptographically secure, Stripe-style public ID.
    Example: usr_8xKd9Fm2qP4vN6sL1cZ0y
    """
    # secrets.choice is natively secure and lightning fast
    random_str = "".join(secrets.choice(BASE62_ALPHABET) for _ in range(length))
    return f"{prefix}_{random_str}"


BsonDecimal = Annotated[Decimal, BeforeValidator(convert_decimal128)]


def _to_float(val: Any) -> float:
    """Safely converts Decimal, float, int, string, or None into a native float."""
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, Decimal):
        return float(val)
    try:
        cleaned = str(val).replace(",", "").strip()
        return float(cleaned)
    except (ValueError, TypeError):
        return 0.0


def format_display_id(val: str | None) -> str:
    """Formats 13-digit Pakistani CNIC as XXXXX-XXXXXXX-X for UI/PDF presentation."""
    if not val:
        return ""
    if len(val) == 13 and val.isdigit():
        return f"{val[:5]}-{val[5:12]}-{val[12:]}"
    return val


def sanitize_id_string(val: str) -> str:
    return re.sub(r"[-\s/.]", "", val.strip()).upper()


def normalize_cnic(cnic: str, is_foreign: bool = False) -> str:
    cleaned = re.sub(r"[-\s/.]", "", cnic.strip()).upper()
    if not is_foreign:
        if not (len(cleaned) == 13 and cleaned.isdigit()):
            raise ValueError(f"Pakistani CNIC must be exactly 13 digits. Got: '{cnic}'")
    else:
        if not re.match(r"^[A-Z0-9]{5,30}$", cleaned):
            raise ValueError(f"Foreign ID must be 5-30 alphanumeric characters. Got: '{cnic}'")
    return cleaned


def normalize_contact_number(phone: str | None, is_foreign: bool = False) -> str | None:
    if not phone:
        return None
    cleaned = re.sub(r"[-\s/().]", "", phone.strip())
    if not is_foreign:
        if cleaned.startswith("+92"):
            cleaned = "0" + cleaned[3:]
        elif cleaned.startswith("0092"):
            cleaned = "0" + cleaned[4:]
        elif cleaned.startswith("92") and len(cleaned) == 12:
            cleaned = "0" + cleaned[2:]

        if not (len(cleaned) == 11 and cleaned.startswith("03") and cleaned.isdigit()):
            raise ValueError(f"Invalid Pakistani mobile number '{phone}'. Must be 11 digits starting with 03.")
    else:
        has_plus = cleaned.startswith("+")
        digits = cleaned.lstrip("+")
        if not (digits.isdigit() and 7 <= len(digits) <= 15):
            raise ValueError(f"Invalid foreign contact number '{phone}'. Must be 7-15 digits.")
        cleaned = ("+" if has_plus else "") + digits
    return cleaned


def generate_secure_password(length: int = 12) -> str:
    """
    Generates a cryptographically strong password containing at least 8 characters
    with uppercase, lowercase, numbers, and special characters.
    """
    if length < 8:
        length = 8

    uppers = string.ascii_uppercase
    lowers = string.ascii_lowercase
    digits = string.digits
    specials = "!@#$%^&*()-_=+"

    # Guarantee at least one character from each required character set
    password = [
        secrets.choice(uppers),
        secrets.choice(lowers),
        secrets.choice(digits),
        secrets.choice(specials),
    ]

    all_chars = uppers + lowers + digits + specials
    password += [secrets.choice(all_chars) for _ in range(length - 4)]

    # Cryptographically secure shuffle of character ordering
    secrets.SystemRandom().shuffle(password)
    return "".join(password)