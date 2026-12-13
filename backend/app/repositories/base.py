"""Repository protocol abstractions for Dependency Inversion (DIP)."""

from datetime import datetime
from decimal import Decimal
from typing import Protocol

from app.models.booking import Booking
from app.models.event import Event
from app.models.types import EventCategory, UserRole
from app.models.user import User


class UserRepositoryProtocol(Protocol):
    """Persistence boundary for `User` entities."""

    def get_by_id(self, user_id: int) -> User | None:
        """Return a `User` by primary key, or None."""
        ...

    def get_by_email(self, email: str) -> User | None:
        """Return a `User` matching email case-insensitively, or None."""
        ...

    def create(
        self,
        *,
        email: str,
        full_name: str,
        hashed_password: str,
        role: UserRole,
        created_at: datetime,
    ) -> User:
        """Persist and return a new `User` entity."""
        ...


class EventRepositoryProtocol(Protocol):
    """Persistence boundary for `Event` entities."""

    def get_by_id(self, event_id: int) -> Event | None:
        """Return an `Event` by primary key, or None."""
        ...

    def get_by_code(self, event_code: str) -> Event | None:
        """Return an `Event` matching event_code case-insensitively, or None."""
        ...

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
        """Persist and return a new `Event` entity."""
        ...

    def save(self, event: Event) -> Event:
        """Persist changes to an existing `Event` entity."""
        ...

    def add_seats(self, *, event_id: int, seats: int, now: datetime) -> Event | None:
        """Atomically increment seats on an upcoming event, or return None."""
        ...

    def delete(self, event: Event) -> None:
        """Delete an existing `Event` entity."""
        ...

    def list_upcoming(self, *, now: datetime) -> list[Event]:
        """Return upcoming events (`date_time > now`) sorted ascending by `date_time, id`."""
        ...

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
        """Search events matching filters, defaulting to upcoming when no date bounds given."""
        ...


class BookingRepositoryProtocol(Protocol):
    """Persistence boundary for `Booking` entities."""

    def get_by_id(self, booking_id: int) -> Booking | None:
        """Return a `Booking` by primary key with user and event loaded, or None."""
        ...

    def exists_for_event(self, event_id: int) -> bool:
        """Return True if any booking row references `event_id`."""
        ...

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
        """Atomically deduct seats on an upcoming event and create a booking, or return None."""
        ...

    def list_by_user(self, user_id: int) -> list[Booking]:
        """Return bookings owned by `user_id` sorted newest first (`booked_at DESC, id DESC`)."""
        ...

    def cancel_booking_atomic(
        self,
        *,
        booking_id: int,
        event_id: int,
        tickets: int,
        cancelled_at: datetime,
    ) -> Booking | None:
        """Atomically cancel a confirmed booking and restore event seats, or return None."""
        ...
