"""Booking orchestration business service."""

from collections.abc import Callable
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationBusinessError,
)
from app.models.booking import Booking
from app.models.event import Event
from app.models.types import BookingStatus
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

    def _get_upcoming_event_or_raise(self, event_id: int, now: datetime) -> Event:
        """Fetch an event and verify it exists and has not yet started."""
        event = self._event_repo.get_by_id(event_id)
        if event is None:
            raise NotFoundError("Event not found.", error_code="EVENT_NOT_FOUND")
        if _to_utc(event.date_time) <= now:
            raise ValidationBusinessError(
                "Cannot book tickets for an event that has already started or passed.",
                error_code="EVENT_IN_PAST",
            )
        return event

    def book_tickets(
        self,
        *,
        user_id: int,
        event_id: int,
        tickets: int,
    ) -> Booking:
        """Reserve seats atomically and persist a confirmed booking with price snapshot."""
        now = self._clock()
        event = self._get_upcoming_event_or_raise(event_id, now)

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

        self._get_upcoming_event_or_raise(event_id, now)
        raise ConflictError(
            "Not enough seats available for this booking.",
            error_code="INSUFFICIENT_SEATS",
        )

    def list_my_bookings(self, *, user_id: int) -> list[Booking]:
        """Return all bookings owned by `user_id` sorted newest first."""
        return self._booking_repo.list_by_user(user_id)

    def cancel_booking(self, *, booking_id: int, user_id: int) -> Booking:
        """Verify ownership, status, and start window, then atomically cancel and restore seats."""
        booking = self._booking_repo.get_by_id(booking_id)
        if booking is None:
            raise NotFoundError("Booking not found.", error_code="BOOKING_NOT_FOUND")
        if booking.user_id != user_id:
            raise ForbiddenError(
                "You are not authorized to cancel this booking.",
                error_code="NOT_BOOKING_OWNER",
            )
        if booking.status == BookingStatus.CANCELLED:
            raise ConflictError(
                "This booking has already been cancelled.",
                error_code="BOOKING_ALREADY_CANCELLED",
            )

        now = self._clock()
        if now >= _to_utc(booking.event.date_time):
            raise ValidationBusinessError(
                "Bookings cannot be cancelled after the event has started.",
                error_code="CANCELLATION_WINDOW_CLOSED",
            )

        cancelled = self._booking_repo.cancel_booking_atomic(
            booking_id=booking.id,
            event_id=booking.event_id,
            tickets=booking.tickets,
            cancelled_at=now,
        )
        if cancelled is None:
            raise ConflictError(
                "This booking has already been cancelled.",
                error_code="BOOKING_ALREADY_CANCELLED",
            )
        return cancelled
