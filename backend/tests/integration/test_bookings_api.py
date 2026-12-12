"""Integration tests for ticket booking and personal bookings endpoints."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.models.event import Event
from app.models.types import EventCategory


@pytest.mark.parametrize(
    "payload",
    [
        {"tickets": True},
        {"tickets": 1.5},
        {"tickets": 2.0},
        {"tickets": 0},
        {"tickets": -1},
        {"tickets": "2"},
        {},
        {"tickets": 2, "extra_field": "unexpected"},
    ],
    ids=[
        "bool_tickets",
        "float_fraction_tickets",
        "float_whole_tickets",
        "zero_tickets",
        "negative_tickets",
        "string_tickets",
        "missing_tickets",
        "extra_field",
    ],
)
def test_book_rejects_boolean_float_zero_and_negative_tickets_with_422(
    client, db_session, user_auth_headers, payload
):
    """POST /api/events/:id/book rejects non-strict-int, < 1, missing, or extra-field bodies with 422."""
    now = datetime.now(timezone.utc)
    event = Event(
        event_code="EVT-BOOK-VAL-1",
        name="Booking Validation Concert",
        venue="Main Hall",
        category=EventCategory.CONCERT,
        date_time=now + timedelta(days=5),
        ticket_price=Decimal("50.00"),
        seats_available=20,
        created_at=now,
        updated_at=now,
    )
    db_session.add(event)
    db_session.commit()
    db_session.refresh(event)

    response = client.post(
        f"/api/events/{event.id}/book",
        json=payload,
        headers=user_auth_headers,
    )

    assert response.status_code == 422
    data = response.json()
    assert data["error_code"] == "VALIDATION_ERROR"
    assert isinstance(data["detail"], str)
    assert isinstance(data["errors"], list)
    assert len(data["errors"]) >= 1
