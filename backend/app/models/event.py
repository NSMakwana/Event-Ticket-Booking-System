"""Event ORM model mapped to the `events` table."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Enum as SAEnum, Index, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.types import EventCategory, UTCDateTime


class Event(Base):
    """Bookable event entity (`events` table) per specs/01-domain-and-rules.md."""

    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint("LENGTH(TRIM(name)) >= 1", name="ck_events_name_nonempty"),
        CheckConstraint("LENGTH(TRIM(venue)) >= 1", name="ck_events_venue_nonempty"),
        CheckConstraint(
            "category IN ('concert', 'conference', 'sports', 'theatre')",
            name="ck_events_category_valid",
        ),
        CheckConstraint("ticket_price >= 0", name="ck_events_ticket_price_nonnegative"),
        CheckConstraint("seats_available >= 0", name="ck_events_seats_nonnegative"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    venue: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[EventCategory] = mapped_column(
        SAEnum(
            EventCategory,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
            native_enum=False,
            length=32,
        ),
        nullable=False,
    )
    date_time: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, index=True)
    ticket_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    seats_available: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)


Index("ix_events_event_code_lower", func.lower(Event.event_code), unique=True)
