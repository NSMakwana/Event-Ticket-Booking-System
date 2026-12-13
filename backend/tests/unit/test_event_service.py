"""Unit tests for EventService using an in-memory fake EventRepository."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.core.exceptions import (
    ConflictError,
    NotFoundError,
    ValidationBusinessError,
)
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

    def list_upcoming(self, *, now: datetime) -> list[Event]:
        return sorted(
            (event for event in self._events if event.date_time > now),
            key=lambda event: (event.date_time, event.id),
        )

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
        results = self._events
        if start_date is None and end_date is None:
            results = [event for event in results if event.date_time > now]
        else:
            if start_date is not None:
                results = [event for event in results if event.date_time >= start_date]
            if end_date is not None:
                results = [event for event in results if event.date_time <= end_date]
        trimmed_name = name.strip().lower() if name else ""
        if trimmed_name:
            results = [event for event in results if trimmed_name in event.name.lower()]
        trimmed_venue = venue.strip().lower() if venue else ""
        if trimmed_venue:
            results = [event for event in results if trimmed_venue in event.venue.lower()]
        if category is not None:
            results = [event for event in results if event.category == category]
        if min_price is not None:
            results = [event for event in results if event.ticket_price >= min_price]
        if max_price is not None:
            results = [event for event in results if event.ticket_price <= max_price]
        return sorted(results, key=lambda event: (event.date_time, event.id))


class FakeBookingRepository:
    """Minimal in-memory booking lookup for EventService.delete_event."""

    def __init__(self, *, has_booking: bool = False) -> None:
        self.has_booking = has_booking
        self.checked_event_ids: list[int] = []

    def exists_for_event(self, event_id: int) -> bool:
        self.checked_event_ids.append(event_id)
        return self.has_booking


def _seed_event(
    repo: FakeEventRepository,
    *,
    event_id: int = 1,
    event_code: str = "EVT-ONE",
    date_time: datetime | None = None,
    seats_available: int = 50,
) -> Event:
    event = Event(
        id=event_id,
        event_code=event_code,
        name="Existing Event",
        venue="Existing Venue",
        category=EventCategory.CONCERT,
        date_time=date_time or datetime(2027, 1, 10, 18, 0, tzinfo=timezone.utc),
        ticket_price=Decimal("25.00"),
        seats_available=seats_available,
        created_at=datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc),
        updated_at=datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc),
    )
    repo._events.append(event)
    repo._next_id = max(repo._next_id, event_id + 1)
    return event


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


@pytest.mark.parametrize("delta_seconds", [-1, 0])
def test_event_service_create_rejects_past_or_exact_now(delta_seconds):
    fixed_now = datetime(2027, 1, 10, 18, 0, tzinfo=timezone.utc)
    repo = FakeEventRepository()
    service = EventService(event_repo=repo, clock=lambda: fixed_now)

    with pytest.raises(ValidationBusinessError) as exc_info:
        service.create_event(
            event_code="EVT-PAST",
            name="Past Event",
            venue="Old Hall",
            category=EventCategory.THEATRE,
            date_time=fixed_now + timedelta(seconds=delta_seconds),
            ticket_price=Decimal("20.00"),
            seats_available=10,
        )

    assert exc_info.value.error_code == "EVENT_IN_PAST"
    assert exc_info.value.status_code == 400


def test_event_service_update_normalizes_fields_and_allows_own_code_case_change():
    fixed_now = datetime(2027, 1, 10, 18, 0, tzinfo=timezone.utc)
    repo = FakeEventRepository()
    event = _seed_event(
        repo,
        date_time=fixed_now + timedelta(days=5),
    )
    service = EventService(event_repo=repo, clock=lambda: fixed_now)

    updated = service.update_event(
        event_id=event.id,
        event_code="  evt-one  ",
        name="  Updated Name  ",
        venue="  Updated Venue  ",
        category=EventCategory.SPORTS,
        date_time=datetime(
            2027, 1, 20, 23, 30, tzinfo=timezone(timedelta(hours=5, minutes=30))
        ),
        ticket_price=Decimal("10.005"),
        seats_available=75,
    )

    assert updated.event_code == "evt-one"
    assert updated.name == "Updated Name"
    assert updated.venue == "Updated Venue"
    assert updated.category == EventCategory.SPORTS
    assert updated.date_time == datetime(2027, 1, 20, 18, 0, tzinfo=timezone.utc)
    assert updated.ticket_price == Decimal("10.01")
    assert updated.seats_available == 75
    assert updated.updated_at == fixed_now


def test_event_service_update_rejects_missing_event_duplicate_code_and_past_dates():
    fixed_now = datetime(2027, 1, 10, 18, 0, tzinfo=timezone.utc)
    repo = FakeEventRepository()
    upcoming = _seed_event(repo, date_time=fixed_now + timedelta(days=5))
    _seed_event(repo, event_id=2, event_code="EVT-TWO")
    service = EventService(event_repo=repo, clock=lambda: fixed_now)

    with pytest.raises(NotFoundError) as missing_exc:
        service.update_event(
            event_id=999,
            event_code="EVT-X",
            name="Missing",
            venue="Missing",
            category=EventCategory.CONFERENCE,
            date_time=fixed_now + timedelta(days=1),
            ticket_price=Decimal("10.00"),
            seats_available=10,
        )
    assert missing_exc.value.error_code == "EVENT_NOT_FOUND"

    with pytest.raises(ConflictError) as duplicate_exc:
        service.update_event(
            event_id=upcoming.id,
            event_code="  evt-two  ",
            name="Collision",
            venue="Hall",
            category=EventCategory.CONFERENCE,
            date_time=fixed_now + timedelta(days=1),
            ticket_price=Decimal("10.00"),
            seats_available=10,
        )
    assert duplicate_exc.value.error_code == "DUPLICATE_EVENT_CODE"

    past_event = _seed_event(
        repo,
        event_id=3,
        event_code="EVT-PAST",
        date_time=fixed_now,
    )
    with pytest.raises(ValidationBusinessError) as past_existing_exc:
        service.update_event(
            event_id=past_event.id,
            event_code="EVT-PAST",
            name="Past",
            venue="Hall",
            category=EventCategory.CONFERENCE,
            date_time=fixed_now + timedelta(days=1),
            ticket_price=Decimal("10.00"),
            seats_available=10,
        )
    assert past_existing_exc.value.error_code == "EVENT_IN_PAST"

    with pytest.raises(ValidationBusinessError) as past_new_exc:
        service.update_event(
            event_id=upcoming.id,
            event_code="EVT-ONE",
            name="Past Date",
            venue="Hall",
            category=EventCategory.CONFERENCE,
            date_time=fixed_now,
            ticket_price=Decimal("10.00"),
            seats_available=10,
        )
    assert past_new_exc.value.error_code == "EVENT_IN_PAST"


def test_event_service_add_seats_increments_upcoming_event():
    fixed_now = datetime(2027, 1, 10, 18, 0, tzinfo=timezone.utc)
    repo = FakeEventRepository()
    event = _seed_event(repo, seats_available=25)
    event.date_time = fixed_now + timedelta(days=3)
    service = EventService(event_repo=repo, clock=lambda: fixed_now)

    updated = service.add_seats(event_id=event.id, seats=50)

    assert updated.seats_available == 75
    assert updated.updated_at == fixed_now


@pytest.mark.parametrize("case", ["missing", "past"])
def test_event_service_add_seats_rejects_missing_or_past_event(case):
    fixed_now = datetime(2027, 1, 10, 18, 0, tzinfo=timezone.utc)
    repo = FakeEventRepository()
    event_id = 999
    if case == "past":
        event = _seed_event(repo, date_time=fixed_now)
        event_id = event.id
    service = EventService(event_repo=repo, clock=lambda: fixed_now)

    if case == "missing":
        with pytest.raises(NotFoundError) as exc_info:
            service.add_seats(event_id=event_id, seats=10)
        assert exc_info.value.error_code == "EVENT_NOT_FOUND"
    else:
        with pytest.raises(ValidationBusinessError) as exc_info:
            service.add_seats(event_id=event_id, seats=10)
        assert exc_info.value.error_code == "EVENT_IN_PAST"


@pytest.mark.parametrize("has_booking", [False, True])
def test_event_service_delete_handles_unbooked_and_booked_events(has_booking):
    fixed_now = datetime(2027, 1, 10, 18, 0, tzinfo=timezone.utc)
    repo = FakeEventRepository()
    event = _seed_event(repo)
    booking_repo = FakeBookingRepository(has_booking=has_booking)
    service = EventService(
        event_repo=repo,
        booking_repo=booking_repo,
        clock=lambda: fixed_now,
    )

    if has_booking:
        with pytest.raises(ConflictError) as exc_info:
            service.delete_event(event_id=event.id)
        assert exc_info.value.error_code == "EVENT_HAS_BOOKINGS"
        assert exc_info.value.status_code == 409
        assert booking_repo.checked_event_ids == [event.id]
        assert repo.get_by_id(event.id) is not None
    else:
        service.delete_event(event_id=event.id)
        assert booking_repo.checked_event_ids == [event.id]
        assert repo.get_by_id(event.id) is None


def test_event_service_delete_rejects_missing_event():
    repo = FakeEventRepository()
    booking_repo = FakeBookingRepository()
    service = EventService(event_repo=repo, booking_repo=booking_repo)

    with pytest.raises(NotFoundError) as exc_info:
        service.delete_event(event_id=999)

    assert exc_info.value.error_code == "EVENT_NOT_FOUND"
    assert booking_repo.checked_event_ids == []


def test_event_service_list_upcoming_passes_injected_clock():
    fixed_now = datetime(2027, 1, 10, 18, 0, tzinfo=timezone.utc)
    repo = FakeEventRepository()
    expected = [_seed_event(repo, date_time=fixed_now + timedelta(days=1))]
    repo.list_upcoming_calls = []

    original_list_upcoming = getattr(repo, "list_upcoming", None)

    def _list_upcoming(*, now):
        repo.list_upcoming_calls.append(now)
        return expected

    repo.list_upcoming = _list_upcoming
    service = EventService(event_repo=repo, clock=lambda: fixed_now)

    assert service.list_upcoming() == expected
    assert repo.list_upcoming_calls == [fixed_now]


def test_event_service_search_normalizes_dates_and_delegates_all_filters():
    fixed_now = datetime(2027, 1, 10, 18, 0, tzinfo=timezone.utc)
    repo = FakeEventRepository()
    repo.search_calls = []
    expected = [_seed_event(repo, date_time=fixed_now + timedelta(days=1))]

    def _search(**kwargs):
        repo.search_calls.append(kwargs)
        return expected

    repo.search = _search
    service = EventService(event_repo=repo, clock=lambda: fixed_now)
    ist = timezone(timedelta(hours=5, minutes=30))

    result = service.search_events(
        name="  jazz  ",
        venue="  hall  ",
        category=EventCategory.CONCERT,
        start_date=datetime(2027, 1, 11, 23, 30, tzinfo=ist),
        end_date=datetime(2027, 1, 12, 23, 30, tzinfo=ist),
        min_price=Decimal("20.00"),
        max_price=Decimal("80.00"),
    )

    assert result == expected
    assert repo.search_calls == [
        {
            "name": "  jazz  ",
            "venue": "  hall  ",
            "category": EventCategory.CONCERT,
            "start_date": datetime(2027, 1, 11, 18, 0, tzinfo=timezone.utc),
            "end_date": datetime(2027, 1, 12, 18, 0, tzinfo=timezone.utc),
            "min_price": Decimal("20.00"),
            "max_price": Decimal("80.00"),
            "now": fixed_now,
        }
    ]


def test_event_service_search_passes_none_date_bounds_and_clock():
    fixed_now = datetime(2027, 1, 10, 18, 0, tzinfo=timezone.utc)
    repo = FakeEventRepository()
    repo.search_calls = []

    def _search(**kwargs):
        repo.search_calls.append(kwargs)
        return []

    repo.search = _search
    service = EventService(event_repo=repo, clock=lambda: fixed_now)

    assert service.search_events() == []
    assert repo.search_calls == [
        {
            "name": None,
            "venue": None,
            "category": None,
            "start_date": None,
            "end_date": None,
            "min_price": None,
            "max_price": None,
            "now": fixed_now,
        }
    ]
