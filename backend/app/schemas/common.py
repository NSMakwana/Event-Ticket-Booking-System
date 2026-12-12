"""Shared Pydantic validators and common response/error schemas placeholder.

TODO 
(TDD): Implement strict whole-number validators (rejecting booleans/floats),
UTC-aware datetime validators, 2-decimal price validation/serialization, and
standard error envelopes (`ErrorResponse`, `ValidationErrorResponse`, `DeleteResponse`).
"""


"""Shared Pydantic field types and serializers across API schemas."""

from datetime import datetime, timezone
from typing import Annotated, Any

from pydantic import BeforeValidator, EmailStr, PlainSerializer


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


NormalizedEmail = Annotated[EmailStr, BeforeValidator(normalize_email)]
TrimmedStr = Annotated[str, BeforeValidator(strip_string)]
UTCDateTimeStr = Annotated[datetime, PlainSerializer(format_utc_z, return_type=str)]