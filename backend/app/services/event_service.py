"""Event management business service."""

from collections.abc import Callable
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from app.core.exceptions import ConflictError, NotFoundError, ValidationBusinessError
from app.models.event import Event
from app.models.types import EventCategory
from app.repositories.base import BookingRepositoryProtocol, EventRepositoryProtocol


def _utc_now() -> datetime:
    """Return current timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


def _quantize_price(ticket_price: Decimal) -> Decimal:
    """Quantize ticket price to two decimal places using ROUND_HALF_UP."""
    return Decimal(ticket_price).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class EventService:
    """Orchestrates event domain rules independent of HTTP transport."""

    def __init__(
        self,
        event_repo: EventRepositoryProtocol,
        booking_repo: BookingRepositoryProtocol | None = None,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._event_repo = event_repo
        self._booking_repo = booking_repo
        self._clock = clock

    def _get_event_or_raise(self, event_id: int) -> Event:
        """Return an event or raise the standard not-found domain error."""
        event = self._event_repo.get_by_id(event_id)
        if event is None:
            raise NotFoundError("Event not found.", error_code="EVENT_NOT_FOUND")
        return event

    def _to_utc(self, value: datetime) -> datetime:
        """Normalize a service timestamp to timezone-aware UTC."""
        return value.astimezone(timezone.utc)

    def _ensure_future_datetime(
        self, target_dt: datetime, now: datetime, message: str
    ) -> None:
        """Reject timestamps at or before `now` with 400 EVENT_IN_PAST."""
        if self._to_utc(target_dt) <= now:
            raise ValidationBusinessError(message, error_code="EVENT_IN_PAST")

    def _ensure_upcoming_event(
        self, event: Event, now: datetime, message: str
    ) -> None:
        """Reject an event that has already started or passed."""
        self._ensure_future_datetime(event.date_time, now, message)

    def _ensure_unique_code(
        self, trimmed_code: str, *, exclude_event_id: int | None = None
    ) -> None:
        """Reject duplicate event codes case-insensitively across distinct events."""
        existing = self._event_repo.get_by_code(trimmed_code)
        if existing is not None and existing.id != exclude_event_id:
            raise ConflictError(
                "An event with this event_code already exists.",
                error_code="DUPLICATE_EVENT_CODE",
            )

    def create_event(
        self,
        *,
        event_code: str,
        name: str,
        venue: str,
        category: EventCategory,
        date_time: datetime,
        ticket_price: Decimal,
        seats_available: int,
    ) -> Event:
        """Persist a new event with trimmed fields and UTC-normalized timestamp."""
        now = self._clock()
        utc_date_time = self._to_utc(date_time)
        self._ensure_future_datetime(
            utc_date_time, now, "Event date_time must be in the future."
        )
        trimmed_code = event_code.strip()
        self._ensure_unique_code(trimmed_code)
        return self._event_repo.create(
            event_code=trimmed_code,
            name=name.strip(),
            venue=venue.strip(),
            category=category,
            date_time=utc_date_time,
            ticket_price=_quantize_price(ticket_price),
            seats_available=seats_available,
            created_at=now,
            updated_at=now,
        )

    def update_event(
        self,
        *,
        event_id: int,
        event_code: str,
        name: str,
        venue: str,
        category: EventCategory,
        date_time: datetime,
        ticket_price: Decimal,
        seats_available: int,
    ) -> Event:
        """Update an upcoming event while enforcing temporal bounds and unique `event_code`."""
        event = self._get_event_or_raise(event_id)

        now = self._clock()
        utc_date_time = self._to_utc(date_time)
        past_msg = "Past events cannot be modified and date_time must be in the future."
        self._ensure_upcoming_event(event, now, past_msg)
        self._ensure_future_datetime(utc_date_time, now, past_msg)

        trimmed_code = event_code.strip()
        self._ensure_unique_code(trimmed_code, exclude_event_id=event_id)

        event.event_code = trimmed_code
        event.name = name.strip()
        event.venue = venue.strip()
        event.category = category
        event.date_time = utc_date_time
        event.ticket_price = _quantize_price(ticket_price)
        event.seats_available = seats_available
        event.updated_at = now
        return self._event_repo.save(event)

    def add_seats(self, *, event_id: int, seats: int) -> Event:
        """Atomically add seats to an upcoming event."""
        now = self._clock()
        updated = self._event_repo.add_seats(event_id=event_id, seats=seats, now=now)
        if updated is not None:
            return updated
        self._get_event_or_raise(event_id)
        raise ValidationBusinessError(
            "Cannot add seats to an event that has already started or passed.",
            error_code="EVENT_IN_PAST",
        )

    def delete_event(self, *, event_id: int) -> None:
        """Delete an event if no bookings reference it."""
        event = self._get_event_or_raise(event_id)
        if self._booking_repo is not None and self._booking_repo.exists_for_event(event_id):
            raise ConflictError(
                "Cannot delete an event that has existing bookings.",
                error_code="EVENT_HAS_BOOKINGS",
            )
        self._event_repo.delete(event)

    def list_upcoming(self) -> list[Event]:
        """List all upcoming events ordered ascending by start time and ID."""
        return self._event_repo.list_upcoming(now=self._clock())

    def search_events(
        self,
        *,
        name: str | None = None,
        venue: str | None = None,
        category: EventCategory | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
    ) -> list[Event]:
        """Search events with optional multi-filter criteria and UTC-normalized dates."""
        utc_start = self._to_utc(start_date) if start_date is not None else None
        utc_end = self._to_utc(end_date) if end_date is not None else None
        return self._event_repo.search(
            name=name,
            venue=venue,
            category=category,
            start_date=utc_start,
            end_date=utc_end,
            min_price=min_price,
            max_price=max_price,
            now=self._clock(),
        )
