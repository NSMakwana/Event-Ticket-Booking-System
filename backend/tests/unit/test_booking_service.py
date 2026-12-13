"""Unit tests for BookingService using in-memory repository fakes."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationBusinessError,
)
from app.models.booking import Booking
from app.models.event import Event
from app.models.types import BookingStatus, EventCategory
from app.models.user import User
from app.models.types import UserRole
from app.services.booking_service import BookingService


class FakeEventRepository:
    """In-memory event repository for BookingService unit tests."""

    def __init__(self, events: list[Event] | None = None) -> None:
        self.events = {event.id: event for event in (events or [])}
        self.create_atomic_result: Booking | None = None

    def get_by_id(self, event_id: int) -> Event | None:
        return self.events.get(event_id)

    def get_by_code(self, event_code: str) -> Event | None:
        return None

    def create(self, **_kwargs):
        raise NotImplementedError

    def save(self, event: Event) -> Event:
        return event

    def add_seats(self, *, event_id: int, seats: int, now: datetime) -> Event | None:
        raise NotImplementedError

    def delete(self, event: Event) -> None:
        raise NotImplementedError


class FakeBookingRepository:
    """In-memory booking repository with configurable atomic outcomes."""

    def __init__(self, bookings: list[Booking] | None = None) -> None:
        self.bookings = {booking.id: booking for booking in (bookings or [])}
        self.create_result: Booking | None = None
        self.cancel_result: Booking | None = None
        self.on_create: object | None = None
        self.create_calls: list[dict[str, object]] = []
        self.cancel_calls: list[dict[str, object]] = []

    def get_by_id(self, booking_id: int) -> Booking | None:
        return self.bookings.get(booking_id)

    def exists_for_event(self, event_id: int) -> bool:
        return any(booking.event_id == event_id for booking in self.bookings.values())

    def create_booking_atomic(
        self,
        *,
        user_id: int,
        event_id: int,
        tickets: int,
        unit_price: Decimal,
        total_price: Decimal,
        booked_at: datetime,
    ) -> Booking | None:
        self.create_calls.append(
            {
                "user_id": user_id,
                "event_id": event_id,
                "tickets": tickets,
                "unit_price": unit_price,
                "total_price": total_price,
                "booked_at": booked_at,
            }
        )
        if callable(self.on_create):
            self.on_create()
        if self.create_result is not None:
            self.bookings[self.create_result.id] = self.create_result
        return self.create_result

    def list_by_user(self, user_id: int) -> list[Booking]:
        return [
            booking
            for booking in self.bookings.values()
            if booking.user_id == user_id
        ]

    def cancel_booking_atomic(
        self,
        *,
        booking_id: int,
        event_id: int,
        tickets: int,
        cancelled_at: datetime,
    ) -> Booking | None:
        self.cancel_calls.append(
            {
                "booking_id": booking_id,
                "event_id": event_id,
                "tickets": tickets,
                "cancelled_at": cancelled_at,
            }
        )
        return self.cancel_result


def _event(
    *,
    event_id: int = 1,
    date_time: datetime,
    seats_available: int = 10,
    ticket_price: Decimal = Decimal("10.00"),
) -> Event:
    fixed_created = datetime(2026, 12, 1, tzinfo=timezone.utc)
    return Event(
        id=event_id,
        event_code=f"EVT-{event_id}",
        name="Unit Event",
        venue="Unit Hall",
        category=EventCategory.CONCERT,
        date_time=date_time,
        ticket_price=ticket_price,
        seats_available=seats_available,
        created_at=fixed_created,
        updated_at=fixed_created,
    )


def _booking(
    *,
    booking_id: int = 10,
    user_id: int = 2,
    event: Event,
    tickets: int = 2,
    status: BookingStatus = BookingStatus.CONFIRMED,
) -> Booking:
    booking = Booking(
        id=booking_id,
        user_id=user_id,
        event_id=event.id,
        tickets=tickets,
        unit_price=event.ticket_price,
        total_price=event.ticket_price * tickets,
        booked_at=datetime(2027, 1, 1, tzinfo=timezone.utc),
        status=status,
        cancelled_at=None,
    )
    booking.event = event
    booking.user = User(
        id=user_id,
        email=f"user{user_id}@example.com",
        full_name="Unit User",
        hashed_password="hash",
        role=UserRole.USER,
        created_at=datetime(2026, 12, 1, tzinfo=timezone.utc),
    )
    return booking


def test_book_tickets_snapshots_half_up_price_and_returns_atomic_booking():
    fixed_now = datetime(2027, 1, 10, 18, 0, tzinfo=timezone.utc)
    event = _event(
        date_time=fixed_now + timedelta(days=5),
        seats_available=10,
        ticket_price=Decimal("10.005"),
    )
    booking = _booking(booking_id=20, event=event, tickets=3)
    event_repo = FakeEventRepository([event])
    booking_repo = FakeBookingRepository()
    booking_repo.create_result = booking
    service = BookingService(
        event_repo=event_repo,
        booking_repo=booking_repo,
        clock=lambda: fixed_now,
    )

    result = service.book_tickets(user_id=2, event_id=event.id, tickets=3)

    assert result is booking
    assert booking_repo.create_calls == [
        {
            "user_id": 2,
            "event_id": event.id,
            "tickets": 3,
            "unit_price": Decimal("10.01"),
            "total_price": Decimal("30.03"),
            "booked_at": fixed_now,
        }
    ]


@pytest.mark.parametrize(
    ("case", "event_id", "tickets", "expected_code"),
    [
        ("missing", 999, 1, "EVENT_NOT_FOUND"),
        ("past", 1, 1, "EVENT_IN_PAST"),
        ("over_capacity", 1, 11, "INSUFFICIENT_SEATS"),
        ("sold_out", 1, 1, "INSUFFICIENT_SEATS"),
    ],
)
def test_book_tickets_rejects_missing_past_and_capacity_cases(
    case, event_id, tickets, expected_code
):
    fixed_now = datetime(2027, 1, 10, 18, 0, tzinfo=timezone.utc)
    event = _event(
        date_time=fixed_now if case == "past" else fixed_now + timedelta(days=1),
        seats_available=0 if case == "sold_out" else 10,
    )
    event_repo = FakeEventRepository([] if case == "missing" else [event])
    booking_repo = FakeBookingRepository()
    service = BookingService(
        event_repo=event_repo,
        booking_repo=booking_repo,
        clock=lambda: fixed_now,
    )

    expected_exception = (
        NotFoundError
        if expected_code == "EVENT_NOT_FOUND"
        else ValidationBusinessError
        if expected_code == "EVENT_IN_PAST"
        else ConflictError
    )
    with pytest.raises(expected_exception) as exc_info:
        service.book_tickets(user_id=2, event_id=event_id, tickets=tickets)

    assert exc_info.value.error_code == expected_code
    assert booking_repo.create_calls == []


def test_book_tickets_distinguishes_atomic_race_for_past_event():
    fixed_now = datetime(2027, 1, 10, 18, 0, tzinfo=timezone.utc)
    event = _event(date_time=fixed_now + timedelta(seconds=1))
    event_repo = FakeEventRepository([event])
    booking_repo = FakeBookingRepository()
    booking_repo.create_result = None
    booking_repo.on_create = lambda: setattr(event, "date_time", fixed_now)
    service = BookingService(
        event_repo=event_repo,
        booking_repo=booking_repo,
        clock=lambda: fixed_now,
    )

    with pytest.raises(ValidationBusinessError) as exc_info:
        service.book_tickets(user_id=2, event_id=event.id, tickets=1)

    assert exc_info.value.error_code == "EVENT_IN_PAST"


def test_list_my_bookings_delegates_to_repository_for_user():
    fixed_now = datetime(2027, 1, 10, 18, 0, tzinfo=timezone.utc)
    event = _event(date_time=fixed_now + timedelta(days=1))
    owned = _booking(booking_id=1, user_id=7, event=event)
    other = _booking(booking_id=2, user_id=8, event=event)
    event_repo = FakeEventRepository([event])
    booking_repo = FakeBookingRepository([owned, other])
    service = BookingService(
        event_repo=event_repo,
        booking_repo=booking_repo,
        clock=lambda: fixed_now,
    )

    assert service.list_my_bookings(user_id=7) == [owned]


def test_cancel_booking_success_uses_injected_clock_and_atomic_parameters():
    fixed_now = datetime(2027, 1, 10, 18, 0, tzinfo=timezone.utc)
    event = _event(date_time=fixed_now + timedelta(seconds=1))
    booking = _booking(booking_id=10, user_id=2, event=event, tickets=3)
    booking_repo = FakeBookingRepository([booking])
    cancelled = _booking(
        booking_id=10,
        user_id=2,
        event=event,
        tickets=3,
        status=BookingStatus.CANCELLED,
    )
    cancelled.cancelled_at = fixed_now
    booking_repo.cancel_result = cancelled
    service = BookingService(
        event_repo=FakeEventRepository([event]),
        booking_repo=booking_repo,
        clock=lambda: fixed_now,
    )

    result = service.cancel_booking(booking_id=booking.id, user_id=2)

    assert result is cancelled
    assert booking_repo.cancel_calls == [
        {
            "booking_id": booking.id,
            "event_id": event.id,
            "tickets": 3,
            "cancelled_at": fixed_now,
        }
    ]


def test_cancel_booking_rejects_missing_owner_and_double_cancel():
    fixed_now = datetime(2027, 1, 10, 18, 0, tzinfo=timezone.utc)
    event = _event(date_time=fixed_now + timedelta(days=1))
    booking_repo = FakeBookingRepository()
    service = BookingService(
        event_repo=FakeEventRepository([event]),
        booking_repo=booking_repo,
        clock=lambda: fixed_now,
    )

    with pytest.raises(NotFoundError) as missing_exc:
        service.cancel_booking(booking_id=999, user_id=2)
    assert missing_exc.value.error_code == "BOOKING_NOT_FOUND"

    owned_by_another = _booking(
        booking_id=11,
        user_id=99,
        event=event,
    )
    booking_repo.bookings[owned_by_another.id] = owned_by_another
    with pytest.raises(ForbiddenError) as owner_exc:
        service.cancel_booking(booking_id=owned_by_another.id, user_id=2)
    assert owner_exc.value.error_code == "NOT_BOOKING_OWNER"

    already_cancelled = _booking(
        booking_id=12,
        user_id=2,
        event=event,
        status=BookingStatus.CANCELLED,
    )
    booking_repo.bookings[already_cancelled.id] = already_cancelled
    with pytest.raises(ConflictError) as cancelled_exc:
        service.cancel_booking(booking_id=already_cancelled.id, user_id=2)
    assert cancelled_exc.value.error_code == "BOOKING_ALREADY_CANCELLED"
    assert booking_repo.cancel_calls == []


@pytest.mark.parametrize("delta_seconds", [0, -1])
def test_cancel_booking_rejects_at_or_after_event_start(delta_seconds):
    fixed_now = datetime(2027, 1, 10, 18, 0, tzinfo=timezone.utc)
    event = _event(date_time=fixed_now + timedelta(seconds=delta_seconds))
    booking = _booking(booking_id=10, user_id=2, event=event)
    booking_repo = FakeBookingRepository([booking])
    service = BookingService(
        event_repo=FakeEventRepository([event]),
        booking_repo=booking_repo,
        clock=lambda: fixed_now,
    )

    with pytest.raises(ValidationBusinessError) as exc_info:
        service.cancel_booking(booking_id=booking.id, user_id=2)

    assert exc_info.value.error_code == "CANCELLATION_WINDOW_CLOSED"
    assert booking_repo.cancel_calls == []


def test_cancel_booking_atomic_race_returns_already_cancelled():
    fixed_now = datetime(2027, 1, 10, 18, 0, tzinfo=timezone.utc)
    event = _event(date_time=fixed_now + timedelta(days=1))
    booking = _booking(booking_id=10, user_id=2, event=event)
    booking_repo = FakeBookingRepository([booking])
    booking_repo.cancel_result = None
    service = BookingService(
        event_repo=FakeEventRepository([event]),
        booking_repo=booking_repo,
        clock=lambda: fixed_now,
    )

    with pytest.raises(ConflictError) as exc_info:
        service.cancel_booking(booking_id=booking.id, user_id=2)

    assert exc_info.value.error_code == "BOOKING_ALREADY_CANCELLED"
