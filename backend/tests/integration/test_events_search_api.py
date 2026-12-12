"""Integration tests for upcoming events listing and multi-filter search (/api/events*)."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi import Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_event_service
from app.core.database import get_db
from app.main import app
from app.models.event import Event
from app.models.types import EventCategory
from app.repositories.booking_repository import SQLAlchemyBookingRepository
from app.repositories.event_repository import SQLAlchemyEventRepository
from app.services.event_service import EventService


def test_list_upcoming_events_excludes_past_and_boundary_now_and_sorts_asc(
    client, db_session
):
    """GET /api/events (Public) omits past/exact-now events and sorts date_time ASC, id ASC."""
    fixed_now = datetime(2027, 1, 10, 18, 0, 0, tzinfo=timezone.utc)

    past_event = Event(
        event_code="EVT-PAST-1",
        name="Past Event",
        venue="Old Hall",
        category=EventCategory.CONCERT,
        date_time=fixed_now - timedelta(seconds=1),
        ticket_price=Decimal("20.00"),
        seats_available=10,
        created_at=fixed_now - timedelta(days=5),
        updated_at=fixed_now - timedelta(days=5),
    )
    boundary_event = Event(
        event_code="EVT-NOW-0",
        name="Boundary Now Event",
        venue="Now Hall",
        category=EventCategory.CONFERENCE,
        date_time=fixed_now,
        ticket_price=Decimal("30.00"),
        seats_available=15,
        created_at=fixed_now - timedelta(days=5),
        updated_at=fixed_now - timedelta(days=5),
    )
    later_future = Event(
        event_code="EVT-UP-LATE",
        name="Later Event",
        venue="Arena C",
        category=EventCategory.SPORTS,
        date_time=fixed_now + timedelta(days=3),
        ticket_price=Decimal("50.00"),
        seats_available=100,
        created_at=fixed_now,
        updated_at=fixed_now,
    )
    tie_first = Event(
        event_code="EVT-UP-TIE-1",
        name="Soonest Tie First",
        venue="Arena A",
        category=EventCategory.THEATRE,
        date_time=fixed_now + timedelta(days=1),
        ticket_price=Decimal("40.00"),
        seats_available=50,
        created_at=fixed_now,
        updated_at=fixed_now,
    )
    tie_second = Event(
        event_code="EVT-UP-TIE-2",
        name="Soonest Tie Second",
        venue="Arena B",
        category=EventCategory.CONCERT,
        date_time=fixed_now + timedelta(days=1),
        ticket_price=Decimal("45.00"),
        seats_available=60,
        created_at=fixed_now,
        updated_at=fixed_now,
    )
    db_session.add_all([past_event, boundary_event, later_future, tie_first, tie_second])
    db_session.commit()

    def _override_event_service(db: Session = Depends(get_db)) -> EventService:
        return EventService(
            event_repo=SQLAlchemyEventRepository(db),
            booking_repo=SQLAlchemyBookingRepository(db),
            clock=lambda: fixed_now,
        )

    app.dependency_overrides[get_event_service] = _override_event_service
    try:
        response = client.get("/api/events")
    finally:
        app.dependency_overrides.pop(get_event_service, None)

    assert response.status_code == 200
    data = response.json()
    assert [item["event_code"] for item in data] == [
        "EVT-UP-TIE-1",
        "EVT-UP-TIE-2",
        "EVT-UP-LATE",
    ]


def test_search_defaults_to_upcoming_when_no_dates_given_and_honors_explicit_past_dates(
    client, db_session
):
    """GET /api/events/search defaults to upcoming events unless start_date/end_date is provided."""
    fixed_now = datetime(2027, 1, 10, 18, 0, 0, tzinfo=timezone.utc)
    past_jazz = Event(
        event_code="EVT-JAZZ-PAST",
        name="Past Jazz Festival",
        venue="Blue Note",
        category=EventCategory.CONCERT,
        date_time=fixed_now - timedelta(days=2),
        ticket_price=Decimal("30.00"),
        seats_available=20,
        created_at=fixed_now - timedelta(days=10),
        updated_at=fixed_now - timedelta(days=10),
    )
    upcoming_jazz = Event(
        event_code="EVT-JAZZ-UP",
        name="Upcoming Jazz Night",
        venue="Blue Note",
        category=EventCategory.CONCERT,
        date_time=fixed_now + timedelta(days=2),
        ticket_price=Decimal("45.00"),
        seats_available=40,
        created_at=fixed_now - timedelta(days=1),
        updated_at=fixed_now - timedelta(days=1),
    )
    upcoming_rock = Event(
        event_code="EVT-ROCK-UP",
        name="Upcoming Rock Concert",
        venue="Stadium",
        category=EventCategory.CONCERT,
        date_time=fixed_now + timedelta(days=1),
        ticket_price=Decimal("60.00"),
        seats_available=100,
        created_at=fixed_now - timedelta(days=1),
        updated_at=fixed_now - timedelta(days=1),
    )
    db_session.add_all([past_jazz, upcoming_jazz, upcoming_rock])
    db_session.commit()

    def _override_event_service(db: Session = Depends(get_db)) -> EventService:
        return EventService(
            event_repo=SQLAlchemyEventRepository(db),
            booking_repo=SQLAlchemyBookingRepository(db),
            clock=lambda: fixed_now,
        )

    app.dependency_overrides[get_event_service] = _override_event_service
    try:
        default_resp = client.get("/api/events/search", params={"name": "jazz"})
        past_start = (fixed_now - timedelta(days=3)).isoformat().replace("+00:00", "Z")
        explicit_resp = client.get(
            "/api/events/search",
            params={"name": "jazz", "start_date": past_start},
        )
    finally:
        app.dependency_overrides.pop(get_event_service, None)

    assert default_resp.status_code == 200
    assert [item["event_code"] for item in default_resp.json()] == ["EVT-JAZZ-UP"]

    assert explicit_resp.status_code == 200
    assert [item["event_code"] for item in explicit_resp.json()] == [
        "EVT-JAZZ-PAST",
        "EVT-JAZZ-UP",
    ]


def test_search_combines_name_venue_category_date_and_price_filters_inclusively(
    client, db_session
):
    """GET /api/events/search combines all filters with AND logic, inclusive bounds, and ignores blanks."""
    fixed_now = datetime(2027, 1, 10, 18, 0, 0, tzinfo=timezone.utc)
    start_bound = fixed_now + timedelta(days=5)
    end_bound = fixed_now + timedelta(days=10)

    events = [
        Event(
            event_code="EVT-MATCH-MIN",
            name="Tech Summit Alpha",
            venue="Convention Center North",
            category=EventCategory.CONFERENCE,
            date_time=start_bound,
            ticket_price=Decimal("50.00"),
            seats_available=100,
            created_at=fixed_now,
            updated_at=fixed_now,
        ),
        Event(
            event_code="EVT-MATCH-MAX",
            name="Global Tech Summit Beta",
            venue="Grand Convention Hall",
            category=EventCategory.CONFERENCE,
            date_time=end_bound,
            ticket_price=Decimal("100.00"),
            seats_available=100,
            created_at=fixed_now,
            updated_at=fixed_now,
        ),
        Event(
            event_code="EVT-WRONG-VENUE",
            name="Tech Summit Gamma",
            venue="City Library",
            category=EventCategory.CONFERENCE,
            date_time=fixed_now + timedelta(days=6),
            ticket_price=Decimal("75.00"),
            seats_available=100,
            created_at=fixed_now,
            updated_at=fixed_now,
        ),
        Event(
            event_code="EVT-WRONG-CAT",
            name="Tech Summit Concert",
            venue="Convention Arena",
            category=EventCategory.CONCERT,
            date_time=fixed_now + timedelta(days=6),
            ticket_price=Decimal("75.00"),
            seats_available=100,
            created_at=fixed_now,
            updated_at=fixed_now,
        ),
        Event(
            event_code="EVT-OUT-OF-PRICE",
            name="Tech Summit VIP",
            venue="Convention Center",
            category=EventCategory.CONFERENCE,
            date_time=fixed_now + timedelta(days=6),
            ticket_price=Decimal("100.01"),
            seats_available=100,
            created_at=fixed_now,
            updated_at=fixed_now,
        ),
        Event(
            event_code="EVT-OUT-OF-DATE",
            name="Tech Summit Late",
            venue="Convention Center",
            category=EventCategory.CONFERENCE,
            date_time=fixed_now + timedelta(days=11),
            ticket_price=Decimal("75.00"),
            seats_available=100,
            created_at=fixed_now,
            updated_at=fixed_now,
        ),
    ]
    db_session.add_all(events)
    db_session.commit()

    def _override_event_service(db: Session = Depends(get_db)) -> EventService:
        return EventService(
            event_repo=SQLAlchemyEventRepository(db),
            booking_repo=SQLAlchemyBookingRepository(db),
            clock=lambda: fixed_now,
        )

    app.dependency_overrides[get_event_service] = _override_event_service
    try:
        combined_resp = client.get(
            "/api/events/search",
            params={
                "name": "  TECH summit  ",
                "venue": "  cOnVeNtIoN  ",
                "category": "conference",
                "start_date": start_bound.isoformat().replace("+00:00", "Z"),
                "end_date": end_bound.isoformat().replace("+00:00", "Z"),
                "min_price": 50,
                "max_price": 100,
            },
        )
        blank_venue_resp = client.get(
            "/api/events/search",
            params={"name": "Tech Summit Gamma", "venue": "   "},
        )
    finally:
        app.dependency_overrides.pop(get_event_service, None)

    assert combined_resp.status_code == 200
    assert [item["event_code"] for item in combined_resp.json()] == [
        "EVT-MATCH-MIN",
        "EVT-MATCH-MAX",
    ]

    assert blank_venue_resp.status_code == 200
    assert [item["event_code"] for item in blank_venue_resp.json()] == [
        "EVT-WRONG-VENUE"
    ]


@pytest.mark.parametrize(
    "params",
    [
        {
            "start_date": "2027-01-20T00:00:00Z",
            "end_date": "2027-01-10T00:00:00Z",
        },
        {"min_price": 100, "max_price": 50},
        {"start_date": "2027-01-10T00:00:00"},
        {"end_date": "2027-01-20T00:00:00"},
        {"min_price": -1},
        {"max_price": -5},
        {"category": "festival"},
    ],
    ids=[
        "inverted_dates",
        "inverted_prices",
        "naive_start_date",
        "naive_end_date",
        "negative_min_price",
        "negative_max_price",
        "invalid_category",
    ],
)
def test_search_rejects_inverted_ranges_naive_dates_or_invalid_category_with_422(
    client, params
):
    """GET /api/events/search rejects invalid ranges, naive dates, negatives, and invalid categories."""
    response = client.get("/api/events/search", params=params)

    assert response.status_code == 422
    data = response.json()
    assert data["error_code"] == "VALIDATION_ERROR"
    assert isinstance(data["detail"], str)
    assert isinstance(data["errors"], list)
    assert len(data["errors"]) >= 1
