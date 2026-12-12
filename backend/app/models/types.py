"""Shared SQLAlchemy custom types and domain enums."""

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from sqlalchemy import DateTime, TypeDecorator
from sqlalchemy.engine import Dialect


class UserRole(str, Enum):
    """Supported authorization roles per specs/01-domain-and-rules.md."""

    USER = "user"
    ADMIN = "admin"


class EventCategory(str, Enum):
    """Supported event categories per specs/01-domain-and-rules.md."""

    CONCERT = "concert"
    CONFERENCE = "conference"
    SPORTS = "sports"
    THEATRE = "theatre"


class BookingStatus(str, Enum):
    """Supported booking lifecycle states per specs/01-domain-and-rules.md."""

    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


class UTCDateTime(TypeDecorator[datetime]):
    """Store datetimes as UTC and hydrate naive SQLite reads with timezone.utc."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(
        self, value: datetime | None, dialect: Dialect
    ) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    def process_result_value(
        self, value: Any, dialect: Dialect
    ) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
