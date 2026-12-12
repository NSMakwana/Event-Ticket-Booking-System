"""SQLAlchemy repository implementation for `Booking` persistence."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.booking import Booking


class SQLAlchemyBookingRepository:
    """Data-access repository for `Booking` entities backed by SQLAlchemy."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def exists_for_event(self, event_id: int) -> bool:
        """Return True if any booking (confirmed or cancelled) references `event_id`."""
        stmt = select(Booking.id).where(Booking.event_id == event_id).limit(1)
        return self._db.scalar(stmt) is not None
