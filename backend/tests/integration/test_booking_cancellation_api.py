"""Integration tests for booking cancellation endpoint (/api/bookings/:id/cancel)."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.core.security import create_access_token, hash_password
from app.models.booking import Booking
from app.models.event import Event
from app.models.types import BookingStatus, EventCategory, UserRole
from app.models.user import User


@pytest.mark.parametrize(
    "case",
    [
        "missing_booking",
        "other_standard_user",
        "admin_non_owner_upcoming_confirmed",
        "admin_non_owner_cancelled_past",
    ],
)
def test_cancel_enforces_404_then_ownership_403_even_for_admin(
    client, db_session, standard_user, admin_user, user_auth_headers, admin_auth_headers, case
):
    """POST /api/bookings/:id/cancel checks 404 before 403 ownership (even for admin, before 409/400)."""
    now = datetime.now(timezone.utc)
    if case == "missing_booking":
        response = client.post("/api/bookings/999/cancel", headers=user_auth_headers)
        assert response.status_code == 404
        data = response.json()
        assert data["error_code"] == "BOOKING_NOT_FOUND"
        assert isinstance(data["detail"], str) and len(data["detail"]) > 0
        return

    is_past_cancelled = case == "admin_non_owner_cancelled_past"
    initial_status = (
        BookingStatus.CANCELLED if is_past_cancelled else BookingStatus.CONFIRMED
    )
    initial_cancelled_at = now - timedelta(days=2) if is_past_cancelled else None
    event = Event(
        event_code=f"EVT-OWN-{case[:8]}",
        name="Ownership Check Concert",
        venue="Main Hall",
        category=EventCategory.CONCERT,
        date_time=now - timedelta(hours=1) if is_past_cancelled else now + timedelta(days=5),
        ticket_price=Decimal("50.00"),
        seats_available=20,
        created_at=now - timedelta(days=5),
        updated_at=now - timedelta(days=5),
    )
    db_session.add(event)
    db_session.flush()

    owner_booking = Booking(
        user_id=standard_user.id,
        event_id=event.id,
        tickets=2,
        unit_price=Decimal("50.00"),
        total_price=Decimal("100.00"),
        booked_at=now - timedelta(days=3),
        status=initial_status,
        cancelled_at=initial_cancelled_at,
    )
    db_session.add(owner_booking)

    caller_headers = admin_auth_headers
    if case == "other_standard_user":
        other_user = User(
            email="other.user@example.com",
            full_name="Other Standard User",
            hashed_password=hash_password("StrongPass123!"),
            role=UserRole.USER,
            created_at=now,
        )
        db_session.add(other_user)
        db_session.flush()
        other_token = create_access_token(
            user_id=other_user.id, email=other_user.email, role=other_user.role.value
        )
        caller_headers = {"Authorization": f"Bearer {other_token}"}

    db_session.commit()
    db_session.refresh(owner_booking)
    assert admin_user.id != standard_user.id

    response = client.post(
        f"/api/bookings/{owner_booking.id}/cancel", headers=caller_headers
    )

    assert response.status_code == 403
    data = response.json()
    assert data["error_code"] == "NOT_BOOKING_OWNER"
    assert isinstance(data["detail"], str) and len(data["detail"]) > 0

    db_session.expire_all()
    persisted_booking = db_session.get(Booking, owner_booking.id)
    persisted_event = db_session.get(Event, event.id)
    assert persisted_booking is not None
    assert persisted_booking.status == initial_status
    assert persisted_booking.cancelled_at == initial_cancelled_at
    assert persisted_event is not None
    assert persisted_event.seats_available == 20
