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
