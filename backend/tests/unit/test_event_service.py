"""Unit tests for EventService using an in-memory fake EventRepository."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app.models.event import Event
from app.models.types import EventCategory
from app.services.event_service import EventService


class FakeEventRepository:
    """In-memory implementation of EventRepositoryProtocol for isolated unit testing."""

    def __init__(self) -> None:
        self._events: list[Event] = []
        self._next_id = 1

    def get_by_id(self, event_id: int) -> Event | None:
        return next((event for event in self._events if event.id == event_id), None)

    def get_by_code(self, event_code: str) -> Event | None:
        target = event_code.strip().lower()
        return next(
            (event for event in self._events if event.event_code.lower() == target),
            None,
        )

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
        event = Event(
            id=self._next_id,
            event_code=event_code,
            name=name,
            venue=venue,
            category=category,
            date_time=date_time,
            ticket_price=ticket_price,
            seats_available=seats_available,
            created_at=created_at,
            updated_at=updated_at,
        )
        self._next_id += 1
        self._events.append(event)
        return event

    def save(self, event: Event) -> Event:
        return event

    def add_seats(self, *, event_id: int, seats: int, now: datetime) -> Event | None:
        event = self.get_by_id(event_id)
        if event is None or event.date_time <= now:
            return None
        event.seats_available += seats
        event.updated_at = now
        return event

    def delete(self, event: Event) -> None:
        self._events = [item for item in self._events if item.id != event.id]


def test_event_service_create_trims_strings_converts_utc_and_rounds_price_half_up():
    """EventService.create_event trims text, normalizes to UTC, and quantizes price HALF_UP."""
    fixed_now = datetime(2026, 12, 12, 12, 0, 0, tzinfo=timezone.utc)
    ist = timezone(timedelta(hours=5, minutes=30))
    repo = FakeEventRepository()
    service = EventService(event_repo=repo, clock=lambda: fixed_now)

    created = service.create_event(
        event_code="  EVT-2027-01  ",
        name="  Jazz Night  ",
        venue="  Blue Note  ",
        category=EventCategory.CONCERT,
        date_time=datetime(2027, 1, 10, 23, 30, 0, tzinfo=ist),
        ticket_price=Decimal("10.005"),
        seats_available=50,
    )

    assert created.id == 1
    assert created.event_code == "EVT-2027-01"
    assert created.name == "Jazz Night"
    assert created.venue == "Blue Note"
    assert created.category == EventCategory.CONCERT
    assert created.date_time == datetime(2027, 1, 10, 18, 0, 0, tzinfo=timezone.utc)
    assert created.date_time.tzinfo == timezone.utc
    assert created.ticket_price == Decimal("10.01")
    assert created.seats_available == 50
    assert created.created_at == fixed_now
    assert created.updated_at == fixed_now
