"""SQLAlchemy repository implementation for `Event` persistence."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.event import Event
from app.models.types import EventCategory


class SQLAlchemyEventRepository:
    """Data-access repository for `Event` entities backed by SQLAlchemy."""

    def __init__(self, db: Session) -> None:
        self._db = db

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
        self._db.commit()
        self._db.refresh(event)
        return event
