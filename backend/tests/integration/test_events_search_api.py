"""Integration tests for upcoming events listing and multi-filter search (/api/events*)."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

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
