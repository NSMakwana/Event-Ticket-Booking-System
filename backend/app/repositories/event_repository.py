"""SQLAlchemy repository implementation for `Event` persistence."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.models.event import Event
from app.models.types import EventCategory


class SQLAlchemyEventRepository:
    """Data-access repository for `Event` entities backed by SQLAlchemy."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def _commit_or_raise_duplicate_code(self, event: Event) -> Event:
        """Commit an event change and map integrity failures to duplicate code."""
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

    def get_by_id(self, event_id: int) -> Event | None:
        """Fetch an event by primary key."""
        return self._db.get(Event, event_id)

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
        return self._commit_or_raise_duplicate_code(event)

    def save(self, event: Event) -> Event:
        """Commit modifications to an existing `Event` row."""
        return self._commit_or_raise_duplicate_code(event)

    def add_seats(self, *, event_id: int, seats: int, now: datetime) -> Event | None:
        """Atomically increment `seats_available` if the event is still upcoming."""
        upcoming_event = update(Event).where(
            Event.id == event_id,
            Event.date_time > now,
        )
        stmt = upcoming_event.values(
            seats_available=Event.seats_available + seats,
            updated_at=now,
        )
        result = self._db.execute(stmt)
        if result.rowcount == 0:
            self._db.rollback()
            return None
        self._db.commit()
        self._db.expire_all()
        return self.get_by_id(event_id)

    def delete(self, event: Event) -> None:
        """Delete an event row, raising ConflictError if bookings reference it."""
        self._db.delete(event)
        try:
            self._db.commit()
        except IntegrityError as exc:
            self._db.rollback()
            raise ConflictError(
                "Cannot delete an event that has existing bookings.",
                error_code="EVENT_HAS_BOOKINGS",
            ) from exc

    def list_upcoming(self, *, now: datetime) -> list[Event]:
        """Return upcoming events (`date_time > now`) ordered by `date_time ASC, id ASC`."""
        stmt = (
            select(Event)
            .where(Event.date_time > now)
            .order_by(Event.date_time.asc(), Event.id.asc())
        )
        return list(self._db.scalars(stmt).all())

    def search(
        self,
        *,
        name: str | None = None,
        venue: str | None = None,
        category: EventCategory | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
        now: datetime,
    ) -> list[Event]:
        """Filter events by all supplied criteria, defaulting to upcoming events."""
        stmt = select(Event)
        if start_date is None and end_date is None:
            stmt = stmt.where(Event.date_time > now)
        else:
            if start_date is not None:
                stmt = stmt.where(Event.date_time >= start_date)
            if end_date is not None:
                stmt = stmt.where(Event.date_time <= end_date)
        for column, raw_text in ((Event.name, name), (Event.venue, venue)):
            trimmed = raw_text.strip() if raw_text else ""
            if trimmed:
                stmt = stmt.where(column.ilike(f"%{trimmed}%"))
        if category is not None:
            stmt = stmt.where(Event.category == category)
        if min_price is not None:
            stmt = stmt.where(Event.ticket_price >= min_price)
        if max_price is not None:
            stmt = stmt.where(Event.ticket_price <= max_price)
        stmt = stmt.order_by(Event.date_time.asc(), Event.id.asc())
        return list(self._db.scalars(stmt).all())
