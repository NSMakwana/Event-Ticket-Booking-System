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


class EventService:
    """Orchestrates event domain rules independent of HTTP transport."""

    def __init__(
        self,
        event_repo: EventRepositoryProtocol,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._event_repo = event_repo
        self._clock = clock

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
        if self._event_repo.get_by_code(trimmed_code) is not None:
            raise ConflictError(
                "An event with this event_code already exists.",
                error_code="DUPLICATE_EVENT_CODE",
            )
        normalized_price = Decimal(ticket_price).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        return self._event_repo.create(
            event_code=trimmed_code,
            name=name.strip(),
            venue=venue.strip(),
            category=category,
            date_time=utc_date_time,
            ticket_price=normalized_price,
            seats_available=seats_available,
            created_at=now,
            updated_at=now,
        )
