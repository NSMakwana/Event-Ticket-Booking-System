"""Event management business service."""

from collections.abc import Callable
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from app.core.exceptions import ConflictError, ValidationBusinessError
from app.models.event import Event
from app.models.types import EventCategory
from app.repositories.base import EventRepositoryProtocol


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
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._event_repo = event_repo
        self._clock = clock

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
        utc_date_time = date_time.astimezone(timezone.utc)
        if utc_date_time <= now:
            raise ValidationBusinessError(
                "Event date_time must be in the future.",
                error_code="EVENT_IN_PAST",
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
        """Update an existing event while enforcing unique `event_code` (excluding self)."""
        event = self._event_repo.get_by_id(event_id)
        if event is None:
            raise ValueError("Event not found.")
        trimmed_code = event_code.strip()
        self._ensure_unique_code(trimmed_code, exclude_event_id=event_id)

        now = self._clock()
        event.event_code = trimmed_code
        event.name = name.strip()
        event.venue = venue.strip()
        event.category = category
        event.date_time = date_time.astimezone(timezone.utc)
        event.ticket_price = _quantize_price(ticket_price)
        event.seats_available = seats_available
        event.updated_at = now
        return self._event_repo.save(event)
