"""SQLAlchemy repository implementation for `Event` persistence."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.models.event import Event
from app.models.types import EventCategory


class SQLAlchemyEventRepository:
    """Data-access repository for `Event` entities backed by SQLAlchemy."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_code(self, event_code: str) -> Event | None:
        """Fetch an event matching `event_code` case-insensitively."""
        stmt = select(Event).where(
            func.lower(Event.event_code) == event_code.strip().lower()
        )
        return self._db.scalar(stmt)

    def create(
        self,
        *,
        event_code: str,
        name: str,
        venue: str,
        category: EventCategory,
        date_time: datetime,
        ticket_price: Decimal,
        seats_available: int,
        created_at: datetime,
        updated_at: datetime,
    ) -> Event:
        """Insert and commit a new `Event` row."""
        event = Event(
            event_code=event_code,
            name=name,
            venue=venue,
            category=category,
            date_time=date_time,
            ticket_price=ticket_price,
            seats_available=seats_available,
            created_at=created_at,
            updated_at=updated_at,
        )
        self._db.add(event)
        try:
            self._db.commit()
        except IntegrityError as exc:
            self._db.rollback()
            raise ConflictError(
                "An event with this event_code already exists.",
                error_code="DUPLICATE_EVENT_CODE",
            ) from exc
        self._db.refresh(event)
        return event
