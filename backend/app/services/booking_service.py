"""Booking orchestration business service."""

from collections.abc import Callable
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from app.core.exceptions import ConflictError, NotFoundError, ValidationBusinessError
from app.models.booking import Booking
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
    ) -> Booking:
        """Reserve seats atomically and persist a confirmed booking with price snapshot."""
        event = self._event_repo.get_by_id(event_id)
        if event is None:
            raise NotFoundError("Event not found.", error_code="EVENT_NOT_FOUND")

        now = self._clock()
        if _to_utc(event.date_time) <= now:
            raise ValidationBusinessError(
                "Cannot book tickets for an event that has already started or passed.",
                error_code="EVENT_IN_PAST",
            )

        if event.seats_available < tickets:
            raise ConflictError(
                "Not enough seats available for this booking.",
                error_code="INSUFFICIENT_SEATS",
            )

        unit_price = Decimal(event.ticket_price).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        total_price = (unit_price * tickets).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        booking = self._booking_repo.create_booking_atomic(
            user_id=user_id,
            event_id=event_id,
            tickets=tickets,
            unit_price=unit_price,
            total_price=total_price,
            booked_at=now,
        )
        if booking is not None:
            return booking

        refreshed = self._event_repo.get_by_id(event_id)
        if refreshed is None:
            raise NotFoundError("Event not found.", error_code="EVENT_NOT_FOUND")
        if _to_utc(refreshed.date_time) <= now:
            raise ValidationBusinessError(
                "Cannot book tickets for an event that has already started or passed.",
                error_code="EVENT_IN_PAST",
            )
        raise ConflictError(
            "Not enough seats available for this booking.",
            error_code="INSUFFICIENT_SEATS",
        )
