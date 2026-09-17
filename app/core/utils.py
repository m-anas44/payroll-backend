import secrets
from decimal import Decimal
from typing import Annotated, Any

from bson.decimal128 import Decimal128
from pydantic import BeforeValidator


def generate_code(prefix: str) -> str:
    random_str = secrets.token_hex(2)
    return f"{prefix}-{random_str}"


def convert_decimal128(v: Any) -> Any:
    """Converts BSON Decimal128 from MongoDB into a standard Python Decimal."""
    if isinstance(v, Decimal128):
        return v.to_decimal()
    return v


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
