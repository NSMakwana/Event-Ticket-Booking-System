"""Shared Pydantic field types, validators, and serializers across API schemas."""

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import math
from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, EmailStr, Field, PlainSerializer, StrictInt


def normalize_email(value: Any) -> Any:
    """Trim surrounding whitespace and lowercase email strings before validation."""
    return value.strip().lower() if isinstance(value, str) else value


def strip_string(value: Any) -> Any:
    """Trim surrounding whitespace on string inputs."""
    return value.strip() if isinstance(value, str) else value


def format_utc_z(value: datetime) -> str:
    """Serialize timezone-aware datetime as UTC ISO-8601 ending in `Z`."""
    utc_dt = (
        value.replace(tzinfo=timezone.utc)
        if value.tzinfo is None
        else value.astimezone(timezone.utc)
    )
    return utc_dt.isoformat().replace("+00:00", "Z")


def validate_non_negative_price(value: Any) -> Decimal:
    """Validate non-negative monetary input with at most two decimal places."""
    if isinstance(value, bool):
        raise ValueError("Price must be a valid number, not a boolean.")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("Price must be a finite number.")
    try:
        dec = (
            Decimal(str(value))
            if isinstance(value, (int, float))
            else Decimal(value)
        )
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError("Price must be a valid decimal number.") from exc
    if not dec.is_finite():
        raise ValueError("Price must be a finite number.")
    if dec < Decimal("0"):
        raise ValueError("Price must be greater than or equal to 0.")
    if dec > Decimal("99999999.99"):
        raise ValueError("Price exceeds maximum allowed value.")
    quantized = dec.quantize(Decimal("0.01"))
    if dec != quantized:
        raise ValueError("Price cannot have more than 2 decimal places.")
    return quantized


NormalizedEmail = Annotated[EmailStr, BeforeValidator(normalize_email)]
TrimmedStr = Annotated[str, BeforeValidator(strip_string)]
UTCDateTimeStr = Annotated[datetime, PlainSerializer(format_utc_z, return_type=str)]
NonNegStrictInt = Annotated[StrictInt, Field(ge=0)]
PosStrictInt = Annotated[StrictInt, Field(ge=1)]
NonNegPrice = Annotated[Decimal, BeforeValidator(validate_non_negative_price)]
DecimalPriceOut = Annotated[
    Decimal,
    PlainSerializer(lambda v: float(round(v, 2)), return_type=float),
]


class DeleteResponse(BaseModel):
    """Standard deletion confirmation payload."""

    message: str
    id: int
