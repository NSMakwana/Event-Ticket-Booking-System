"""Integration tests for event management endpoints (/api/events/*)."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi import Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_event_service
from app.core.database import get_db
from app.core.security import create_access_token
from app.main import app
from app.models.event import Event
from app.models.types import EventCategory, UserRole
from app.models.user import User
from app.repositories.event_repository import SQLAlchemyEventRepository
from app.services.event_service import EventService


def _admin_headers(db_session) -> dict[str, str]:
    """Seed an admin user and return Bearer authentication headers."""
    admin = User(
        email="admin@example.com",
        full_name="Admin User",
        hashed_password="not-used-for-token-auth",
        role=UserRole.ADMIN,
        created_at=datetime.now(timezone.utc),
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)
    token = create_access_token(user_id=admin.id, email=admin.email, role=admin.role.value)
    return {"Authorization": f"Bearer {token}"}


def test_create_event_rejects_naive_datetime_with_422(client, db_session):
    """POST /api/events rejects naive date_time strings lacking timezone offset."""
    headers = _admin_headers(db_session)
    payload = {
        "event_code": "EVT-2027-001",
        "name": "Winter Jazz Gala",
        "venue": "Symphony Hall",
        "category": "concert",
        "date_time": "2027-01-10T18:00:00",
        "ticket_price": 75.5,
        "seats_available": 200,
    }

    response = client.post("/api/events", json=payload, headers=headers)

    assert response.status_code == 422
    data = response.json()
    assert data["error_code"] == "VALIDATION_ERROR"
    assert isinstance(data["detail"], str)
    assert isinstance(data["errors"], list)
    assert any("date_time" in err["field"] for err in data["errors"])


def test_create_event_converts_offset_datetime_to_utc_z_and_allows_zero_price_and_seats(
    client, db_session
):
    """POST /api/events converts offset date_time to UTC Z and permits 0 price/seats."""
    headers = _admin_headers(db_session)
    payload = {
        "event_code": "  EVT-FREE-01  ",
        "name": "  Community Meetup  ",
        "venue": "  City Library  ",
        "category": "conference",
        "date_time": "2027-01-10T23:30:00+05:30",
        "ticket_price": 0,
        "seats_available": 0,
    }

    response = client.post("/api/events", json=payload, headers=headers)

    assert response.status_code == 201
    data = response.json()
    assert isinstance(data["id"], int)
    assert data["id"] >= 1
    assert data["event_code"] == "EVT-FREE-01"
    assert data["name"] == "Community Meetup"
    assert data["venue"] == "City Library"
    assert data["category"] == "conference"
    assert data["date_time"] == "2027-01-10T18:00:00Z"
    assert data["ticket_price"] == 0.0
    assert not isinstance(data["ticket_price"], bool)
    assert data["seats_available"] == 0
    assert data["created_at"].endswith("Z")
    assert data["updated_at"].endswith("Z")


@pytest.mark.parametrize(
    "delta_seconds",
    [-1, 0],
    ids=["past_1s", "exact_now"],
)
def test_create_event_rejects_past_or_exact_now_datetime_with_400(
    client, db_session, delta_seconds
):
    """POST /api/events rejects date_time <= now_utc with 400 EVENT_IN_PAST."""
    headers = _admin_headers(db_session)
    fixed_now = datetime(2027, 1, 10, 18, 0, 0, tzinfo=timezone.utc)

    def _override_event_service(db: Session = Depends(get_db)) -> EventService:
        return EventService(
            event_repo=SQLAlchemyEventRepository(db),
            clock=lambda: fixed_now,
        )

    app.dependency_overrides[get_event_service] = _override_event_service
    try:
        target_dt = (
            (fixed_now + timedelta(seconds=delta_seconds))
            .isoformat()
            .replace("+00:00", "Z")
        )
        response = client.post(
            "/api/events",
            json={
                "event_code": "EVT-PAST-001",
                "name": "Expired Show",
                "venue": "Old Hall",
                "category": "theatre",
                "date_time": target_dt,
                "ticket_price": 25.0,
                "seats_available": 50,
            },
            headers=headers,
        )
    finally:
        app.dependency_overrides.pop(get_event_service, None)

    assert response.status_code == 400
    data = response.json()
    assert data["error_code"] == "EVENT_IN_PAST"
    assert isinstance(data["detail"], str)
    assert len(data["detail"]) > 0


@pytest.mark.parametrize(
    "overrides",
    [
        {"ticket_price": 19.999},
        {"ticket_price": True},
        {"ticket_price": -1.0},
        {"seats_available": True},
        {"seats_available": 5.0},
        {"seats_available": -1},
        {"category": "festival"},
        {"extra_field": "unexpected"},
        {"event_code": "   "},
    ],
    ids=[
        "excess_decimals_price",
        "bool_price",
        "negative_price",
        "bool_seats",
        "float_seats",
        "negative_seats",
        "invalid_category",
        "extra_field",
        "blank_event_code",
    ],
)
def test_create_event_rejects_excess_price_decimals_bool_seats_or_invalid_category_with_422(
    client, db_session, overrides
):
    """POST /api/events enforces strict price decimals, strict non-neg int seats, category, and extra=forbid."""
    headers = _admin_headers(db_session)
    future_iso = (
        (datetime.now(timezone.utc) + timedelta(days=7))
        .isoformat()
        .replace("+00:00", "Z")
    )
    payload = {
        "event_code": "EVT-VALID-01",
        "name": "Valid Event",
        "venue": "Main Hall",
        "category": "concert",
        "date_time": future_iso,
        "ticket_price": 25.50,
        "seats_available": 100,
        **overrides,
    }

    response = client.post("/api/events", json=payload, headers=headers)

    assert response.status_code == 422
    data = response.json()
    assert data["error_code"] == "VALIDATION_ERROR"
    assert isinstance(data["detail"], str)
    assert isinstance(data["errors"], list)
    assert len(data["errors"]) >= 1


def test_create_event_rejects_duplicate_event_code_case_insensitively_with_409(
    client, db_session
):
    """POST /api/events rejects duplicate event_code (case-insensitive) with 409."""
    headers = _admin_headers(db_session)
    future_iso = (
        (datetime.now(timezone.utc) + timedelta(days=7))
        .isoformat()
        .replace("+00:00", "Z")
    )
    first_resp = client.post(
        "/api/events",
        json={
            "event_code": "EVT-2027-001",
            "name": "First Concert",
            "venue": "Arena A",
            "category": "concert",
            "date_time": future_iso,
            "ticket_price": 40.0,
            "seats_available": 100,
        },
        headers=headers,
    )
    assert first_resp.status_code == 201

    dup_resp = client.post(
        "/api/events",
        json={
            "event_code": "  evt-2027-001  ",
            "name": "Second Concert",
            "venue": "Arena B",
            "category": "concert",
            "date_time": future_iso,
            "ticket_price": 55.0,
            "seats_available": 80,
        },
        headers=headers,
    )

    assert dup_resp.status_code == 409
    data = dup_resp.json()
    assert data["error_code"] == "DUPLICATE_EVENT_CODE"
    assert isinstance(data["detail"], str)
    assert len(data["detail"]) > 0


def test_update_event_allows_own_event_code_but_rejects_collision_with_other_event(
    client, db_session
):
    """PUT /api/events/:id permits keeping own code (any case) but rejects colliding with another event."""
    headers = _admin_headers(db_session)
    future_iso = (
        (datetime.now(timezone.utc) + timedelta(days=10))
        .isoformat()
        .replace("+00:00", "Z")
    )
    updated_iso = (
        (datetime.now(timezone.utc) + timedelta(days=15))
        .isoformat()
        .replace("+00:00", "Z")
    )

    event_1 = client.post(
        "/api/events",
        json={
            "event_code": "EVT-ALPHA-01",
            "name": "Alpha Event",
            "venue": "Hall A",
            "category": "conference",
            "date_time": future_iso,
            "ticket_price": 45.0,
            "seats_available": 100,
        },
        headers=headers,
    ).json()

    event_2_resp = client.post(
        "/api/events",
        json={
            "event_code": "EVT-BETA-02",
            "name": "Beta Event",
            "venue": "Hall B",
            "category": "sports",
            "date_time": future_iso,
            "ticket_price": 80.0,
            "seats_available": 200,
        },
        headers=headers,
    )
    assert event_2_resp.status_code == 201

    self_update = client.put(
        f"/api/events/{event_1['id']}",
        json={
            "event_code": "  evt-alpha-01  ",
            "name": "Updated Alpha",
            "venue": "Grand Hall A",
            "category": "theatre",
            "date_time": updated_iso,
            "ticket_price": 60.0,
            "seats_available": 150,
        },
        headers=headers,
    )

    assert self_update.status_code == 200
    updated_data = self_update.json()
    assert updated_data["id"] == event_1["id"]
    assert updated_data["event_code"] == "evt-alpha-01"
    assert updated_data["name"] == "Updated Alpha"
    assert updated_data["venue"] == "Grand Hall A"
    assert updated_data["category"] == "theatre"
    assert updated_data["ticket_price"] == 60.0
    assert updated_data["seats_available"] == 150
    assert updated_data["updated_at"].endswith("Z")

    collision_update = client.put(
        f"/api/events/{event_1['id']}",
        json={
            "event_code": "evt-beta-02",
            "name": "Colliding Alpha",
            "venue": "Grand Hall A",
            "category": "theatre",
            "date_time": updated_iso,
            "ticket_price": 60.0,
            "seats_available": 150,
        },
        headers=headers,
    )

    assert collision_update.status_code == 409
    err_data = collision_update.json()
    assert err_data["error_code"] == "DUPLICATE_EVENT_CODE"
    assert isinstance(err_data["detail"], str)
    assert len(err_data["detail"]) > 0


@pytest.mark.parametrize(
    ("case", "expected_status", "expected_code"),
    [
        ("missing_id", 404, "EVENT_NOT_FOUND"),
        ("past_target_event", 400, "EVENT_IN_PAST"),
        ("past_new_date", 400, "EVENT_IN_PAST"),
    ],
)
def test_update_event_rejects_missing_id_with_404_and_past_event_or_past_date_with_400(
    client, db_session, case, expected_status, expected_code
):
    """PUT /api/events/:id rejects unknown IDs (404) and past target or past new date (400)."""
    headers = _admin_headers(db_session)
    fixed_now = datetime(2027, 1, 10, 18, 0, 0, tzinfo=timezone.utc)

    def _override_event_service(db: Session = Depends(get_db)) -> EventService:
        return EventService(
            event_repo=SQLAlchemyEventRepository(db),
            clock=lambda: fixed_now,
        )

    target_id = 999
    new_date = fixed_now + timedelta(days=5)

    if case == "past_target_event":
        past_event = Event(
            event_code="EVT-PAST-UPD",
            name="Already Started",
            venue="Old Venue",
            category=EventCategory.CONCERT,
            date_time=fixed_now,
            ticket_price=Decimal("30.00"),
            seats_available=20,
            created_at=fixed_now - timedelta(days=10),
            updated_at=fixed_now - timedelta(days=10),
        )
        db_session.add(past_event)
        db_session.commit()
        db_session.refresh(past_event)
        target_id = past_event.id
    elif case == "past_new_date":
        upcoming_event = Event(
            event_code="EVT-UP-UPD",
            name="Upcoming Event",
            venue="Main Venue",
            category=EventCategory.CONCERT,
            date_time=fixed_now + timedelta(days=5),
            ticket_price=Decimal("30.00"),
            seats_available=20,
            created_at=fixed_now - timedelta(days=1),
            updated_at=fixed_now - timedelta(days=1),
        )
        db_session.add(upcoming_event)
        db_session.commit()
        db_session.refresh(upcoming_event)
        target_id = upcoming_event.id
        new_date = fixed_now

    app.dependency_overrides[get_event_service] = _override_event_service
    try:
        response = client.put(
            f"/api/events/{target_id}",
            json={
                "event_code": "EVT-NEW-CODE",
                "name": "Updated Name",
                "venue": "Updated Venue",
                "category": "conference",
                "date_time": new_date.isoformat().replace("+00:00", "Z"),
                "ticket_price": 45.0,
                "seats_available": 50,
            },
            headers=headers,
        )
    finally:
        app.dependency_overrides.pop(get_event_service, None)

    assert response.status_code == expected_status
    data = response.json()
    assert data["error_code"] == expected_code
    assert isinstance(data["detail"], str)
    assert len(data["detail"]) > 0


@pytest.mark.parametrize(
    ("case", "payload", "expected_status", "expected_code"),
    [
        ("seats_zero", {"seats": 0}, 422, "VALIDATION_ERROR"),
        ("seats_negative", {"seats": -5}, 422, "VALIDATION_ERROR"),
        ("seats_bool", {"seats": True}, 422, "VALIDATION_ERROR"),
        ("seats_float", {"seats": 5.5}, 422, "VALIDATION_ERROR"),
        ("extra_field", {"seats": 10, "extra": 1}, 422, "VALIDATION_ERROR"),
        ("missing_event", {"seats": 10}, 404, "EVENT_NOT_FOUND"),
        ("past_event", {"seats": 10}, 400, "EVENT_IN_PAST"),
        ("valid_increment", {"seats": 50}, 200, None),
    ],
)
def test_add_seats_validates_strict_int_rejects_past_event_and_increments_atomically(
    client, db_session, case, payload, expected_status, expected_code
):
    """POST /api/events/:id/add-seats validates strict int >= 1, rejects past/missing events, and increments."""
    headers = _admin_headers(db_session)
    fixed_now = datetime(2027, 1, 10, 18, 0, 0, tzinfo=timezone.utc)

    def _override_event_service(db: Session = Depends(get_db)) -> EventService:
        return EventService(
            event_repo=SQLAlchemyEventRepository(db),
            clock=lambda: fixed_now,
        )

    target_id = 999
    if case != "missing_event":
        event_dt = (
            fixed_now if case == "past_event" else fixed_now + timedelta(days=3)
        )
        seeded = Event(
            event_code="EVT-SEATS-01",
            name="Seat Test Event",
            venue="Main Hall",
            category=EventCategory.CONCERT,
            date_time=event_dt,
            ticket_price=Decimal("40.00"),
            seats_available=25,
            created_at=fixed_now - timedelta(days=2),
            updated_at=fixed_now - timedelta(days=2),
        )
        db_session.add(seeded)
        db_session.commit()
        db_session.refresh(seeded)
        target_id = seeded.id

    app.dependency_overrides[get_event_service] = _override_event_service
    try:
        response = client.post(
            f"/api/events/{target_id}/add-seats",
            json=payload,
            headers=headers,
        )
    finally:
        app.dependency_overrides.pop(get_event_service, None)

    assert response.status_code == expected_status
    data = response.json()
    if expected_code is not None:
        assert data["error_code"] == expected_code
        assert isinstance(data["detail"], str)
        assert len(data["detail"]) > 0
    else:
        assert data["id"] == target_id
        assert data["seats_available"] == 75
        assert data["updated_at"] == fixed_now.isoformat().replace("+00:00", "Z")


@pytest.mark.parametrize(
    ("case", "expected_status", "expected_code"),
    [
        ("missing_id", 404, "EVENT_NOT_FOUND"),
        ("confirmed_booking", 409, "EVENT_HAS_BOOKINGS"),
        ("cancelled_booking", 409, "EVENT_HAS_BOOKINGS"),
        ("unbooked_event", 200, None),
    ],
)
def test_delete_event_blocked_with_409_when_confirmed_or_cancelled_bookings_exist(
    client, db_session, case, expected_status, expected_code
):
    """DELETE /api/events/:id returns 404 if missing, 409 if any booking exists, or 200 on delete."""
    headers = _admin_headers(db_session)
    now = datetime.now(timezone.utc)
    target_id = 999

    if case != "missing_id":
        seeded_event = Event(
            event_code="EVT-DEL-01",
            name="Deletable Check Event",
            venue="Main Hall",
            category=EventCategory.CONFERENCE,
            date_time=now + timedelta(days=5),
            ticket_price=Decimal("40.00"),
            seats_available=50,
            created_at=now,
            updated_at=now,
        )
        db_session.add(seeded_event)
        db_session.commit()
        db_session.refresh(seeded_event)
        target_id = seeded_event.id

        if case in ("confirmed_booking", "cancelled_booking"):
            from app.models.booking import Booking
            from app.models.types import BookingStatus

            customer = User(
                email="buyer@example.com",
                full_name="Buyer User",
                hashed_password="not-used-for-token-auth",
                role=UserRole.USER,
                created_at=now,
            )
            db_session.add(customer)
            db_session.commit()
            db_session.refresh(customer)

            status_val = (
                BookingStatus.CONFIRMED
                if case == "confirmed_booking"
                else BookingStatus.CANCELLED
            )
            booking = Booking(
                user_id=customer.id,
                event_id=seeded_event.id,
                tickets=2,
                unit_price=Decimal("40.00"),
                total_price=Decimal("80.00"),
                booked_at=now,
                status=status_val,
                cancelled_at=now if status_val == BookingStatus.CANCELLED else None,
            )
            db_session.add(booking)
            db_session.commit()

    response = client.delete(f"/api/events/{target_id}", headers=headers)

    assert response.status_code == expected_status
    data = response.json()
    if expected_code is not None:
        assert data["error_code"] == expected_code
        assert isinstance(data["detail"], str)
        assert len(data["detail"]) > 0
    else:
        assert data == {"message": "Event deleted successfully", "id": target_id}
        db_session.expire_all()
        assert db_session.get(Event, target_id) is None
