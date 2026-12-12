"""Booking orchestration business service."""

from collections.abc import Callable
from datetime import datetime, timezone

from app.core.exceptions import NotFoundError, ValidationBusinessError
from app.repositories.base import BookingRepositoryProtocol, EventRepositoryProtocol


def _utc_now() -> datetime:
    """Return current timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


def _to_utc(value: datetime) -> datetime:
    """Normalize a datetime to timezone-aware UTC."""
    return (
        value.replace(tzinfo=timezone.utc)
        if value.tzinfo is None
        else value.astimezone(timezone.utc)
    )


class BookingService:
    """Orchestrates ticket booking and cancellation rules independent of HTTP."""

    def __init__(
        self,
        event_repo: EventRepositoryProtocol,
        booking_repo: BookingRepositoryProtocol,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._event_repo = event_repo
        self._booking_repo = booking_repo
        self._clock = clock

    def book_tickets(
        self,
        *,
        user_id: int,
        event_id: int,
        tickets: int,
    ) -> dict[str, object]:
        """Validate event existence/timing and orchestrate booking (capacity/save pending TDD)."""
        event = self._event_repo.get_by_id(event_id)
        if event is None:
            raise NotFoundError("Event not found.", error_code="EVENT_NOT_FOUND")

        now = self._clock()
        if _to_utc(event.date_time) <= now:
            raise ValidationBusinessError(
                "Cannot book tickets for an event that has already started or passed.",
                error_code="EVENT_IN_PAST",
            )

        return {"event_id": event_id, "user_id": user_id, "tickets": tickets}
