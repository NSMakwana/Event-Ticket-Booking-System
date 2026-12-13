"""SQLAlchemy repository implementation for `Booking` persistence."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload

from app.models.booking import Booking
from app.models.event import Event
from app.models.types import BookingStatus


class SQLAlchemyBookingRepository:
    """Data-access repository for `Booking` entities backed by SQLAlchemy."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def _release_read_transaction(self) -> None:
        """Close any preceding read-only transaction before an atomic write."""
        if self._db.in_transaction():
            self._db.commit()

    def get_by_id(self, booking_id: int) -> Booking | None:
        """Fetch a booking by primary key with eager-loaded user and event."""
        stmt = (
            select(Booking)
            .options(joinedload(Booking.user), joinedload(Booking.event))
            .where(Booking.id == booking_id)
        )
        return self._db.scalar(stmt)

    def exists_for_event(self, event_id: int) -> bool:
        """Return True if any booking (confirmed or cancelled) references `event_id`."""
        stmt = select(Booking.id).where(Booking.event_id == event_id).limit(1)
        return self._db.scalar(stmt) is not None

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
        """Atomically decrement seats on an upcoming event and create a confirmed booking."""
        self._release_read_transaction()

        stmt = (
            update(Event)
            .where(
                Event.id == event_id,
                Event.date_time > booked_at,
                Event.seats_available >= tickets,
            )
            .values(
                seats_available=Event.seats_available - tickets,
                updated_at=booked_at,
            )
        )
        try:
            result = self._db.execute(stmt)
            if result.rowcount == 0:
                self._db.rollback()
                return None

            booking = Booking(
                user_id=user_id,
                event_id=event_id,
                tickets=tickets,
                unit_price=unit_price,
                total_price=total_price,
                booked_at=booked_at,
                status=BookingStatus.CONFIRMED,
                cancelled_at=None,
            )
            self._db.add(booking)
            self._db.commit()
        except Exception:
            self._db.rollback()
            raise

        self._db.expire_all()
        return self.get_by_id(booking.id)

    def cancel_booking_atomic(
        self,
        *,
        booking_id: int,
        event_id: int,
        tickets: int,
        cancelled_at: datetime,
    ) -> Booking | None:
        """Atomically flip a confirmed booking to cancelled and restore event seats."""
        self._release_read_transaction()

        booking_stmt = (
            update(Booking)
            .where(
                Booking.id == booking_id,
                Booking.status == BookingStatus.CONFIRMED,
            )
            .values(
                status=BookingStatus.CANCELLED,
                cancelled_at=cancelled_at,
            )
        )
        event_stmt = (
            update(Event)
            .where(Event.id == event_id)
            .values(
                seats_available=Event.seats_available + tickets,
                updated_at=cancelled_at,
            )
        )
        try:
            result = self._db.execute(booking_stmt)
            if result.rowcount == 0:
                self._db.rollback()
                return None

            self._db.execute(event_stmt)
            self._db.commit()
        except Exception:
            self._db.rollback()
            raise

        self._db.expire_all()
        return self.get_by_id(booking_id)

    def list_by_user(self, user_id: int) -> list[Booking]:
        """Return all bookings owned by `user_id` ordered by `booked_at DESC, id DESC`."""
        stmt = (
            select(Booking)
            .options(joinedload(Booking.user), joinedload(Booking.event))
            .where(Booking.user_id == user_id)
            .order_by(Booking.booked_at.desc(), Booking.id.desc())
        )
        return list(self._db.scalars(stmt).all())
