"""Integration tests for event management endpoints (/api/events/*)."""

from datetime import datetime, timedelta, timezone

import pytest
from fastapi import Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_event_service
from app.core.database import get_db
from app.core.security import create_access_token
from app.main import app
from app.models.types import UserRole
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
