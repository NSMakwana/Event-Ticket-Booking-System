"""Integration tests for booking cancellation endpoint (/api/bookings/:id/cancel)."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import threading

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

import app.main as main_module
from app.api.dependencies import get_booking_service
from app.core.database import Base, create_engine_for_url, get_db
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models.booking import Booking
from app.models.event import Event
from app.models.types import BookingStatus, EventCategory, UserRole
from app.models.user import User
from app.repositories.booking_repository import SQLAlchemyBookingRepository
from app.repositories.event_repository import SQLAlchemyEventRepository
from app.services.booking_service import BookingService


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


def test_cancel_restores_seats_once_and_rejects_second_cancel_with_409(
    client, db_session, standard_user, user_auth_headers
):
    """First cancel marks cancelled, sets cancelled_at, restores seats; second cancel fails with 409."""
    fixed_now = datetime(2027, 1, 10, 18, 0, 0, tzinfo=timezone.utc)
    event = Event(
        event_code="EVT-CAN-01",
        name="Cancellable Concert",
        venue="Symphony Hall",
        category=EventCategory.CONCERT,
        date_time=fixed_now + timedelta(days=5),
        ticket_price=Decimal("40.00"),
        seats_available=10,
        created_at=fixed_now - timedelta(days=3),
        updated_at=fixed_now - timedelta(days=3),
    )
    db_session.add(event)
    db_session.flush()

    booking = Booking(
        user_id=standard_user.id,
        event_id=event.id,
        tickets=3,
        unit_price=Decimal("40.00"),
        total_price=Decimal("120.00"),
        booked_at=fixed_now - timedelta(days=1),
        status=BookingStatus.CONFIRMED,
        cancelled_at=None,
    )
    db_session.add(booking)
    db_session.commit()
    db_session.refresh(booking)

    def _override_booking_service(db: Session = Depends(get_db)) -> BookingService:
        return BookingService(
            event_repo=SQLAlchemyEventRepository(db),
            booking_repo=SQLAlchemyBookingRepository(db),
            clock=lambda: fixed_now,
        )

    app.dependency_overrides[get_booking_service] = _override_booking_service
    try:
        first_resp = client.post(
            f"/api/bookings/{booking.id}/cancel",
            headers=user_auth_headers,
        )
        assert first_resp.status_code == 200
        first_data = first_resp.json()
        assert first_data["id"] == booking.id
        assert first_data["status"] == "cancelled"
        assert first_data["cancelled_at"] == fixed_now.isoformat().replace("+00:00", "Z")
        assert first_data["tickets"] == 3
        assert first_data["unit_price"] == 40.0
        assert first_data["total_price"] == 120.0
        assert first_data["user"] == {
            "id": standard_user.id,
            "email": standard_user.email,
            "full_name": standard_user.full_name,
        }
        assert first_data["event"]["id"] == event.id

        db_session.expire_all()
        persisted_event = db_session.get(Event, event.id)
        persisted_booking = db_session.get(Booking, booking.id)
        assert persisted_event is not None
        assert persisted_event.seats_available == 13
        assert persisted_event.updated_at == fixed_now
        assert persisted_booking is not None
        assert persisted_booking.status == BookingStatus.CANCELLED
        assert persisted_booking.cancelled_at == fixed_now

        second_resp = client.post(
            f"/api/bookings/{booking.id}/cancel",
            headers=user_auth_headers,
        )
        assert second_resp.status_code == 409
        second_data = second_resp.json()
        assert second_data["error_code"] == "BOOKING_ALREADY_CANCELLED"
        assert isinstance(second_data["detail"], str) and len(second_data["detail"]) > 0

        db_session.expire_all()
        persisted_event_after = db_session.get(Event, event.id)
        persisted_booking_after = db_session.get(Booking, booking.id)
        assert persisted_event_after is not None
        assert persisted_event_after.seats_available == 13
        assert persisted_booking_after is not None
        assert persisted_booking_after.status == BookingStatus.CANCELLED
        assert persisted_booking_after.cancelled_at == fixed_now
    finally:
        app.dependency_overrides.pop(get_booking_service, None)


@pytest.mark.parametrize(
    ("case", "delta_seconds", "initial_status", "expected_status", "expected_code"),
    [
        ("exact_start", 0, BookingStatus.CONFIRMED, 400, "CANCELLATION_WINDOW_CLOSED"),
        ("after_start_1s", -1, BookingStatus.CONFIRMED, 400, "CANCELLATION_WINDOW_CLOSED"),
        (
            "already_cancelled_past",
            -60,
            BookingStatus.CANCELLED,
            409,
            "BOOKING_ALREADY_CANCELLED",
        ),
        ("one_second_before", 1, BookingStatus.CONFIRMED, 200, None),
    ],
)
def test_cancel_rejects_at_or_after_event_start_time_with_400(
    client,
    db_session,
    standard_user,
    user_auth_headers,
    case,
    delta_seconds,
    initial_status,
    expected_status,
    expected_code,
):
    """POST /api/bookings/:id/cancel enforces 409 before 400 and rejects now_utc >= event.date_time."""
    fixed_now = datetime(2027, 1, 10, 18, 0, 0, tzinfo=timezone.utc)
    initial_cancelled_at = (
        fixed_now - timedelta(hours=2)
        if initial_status == BookingStatus.CANCELLED
        else None
    )
    event = Event(
        event_code=f"EVT-WIN-{case[:8]}",
        name="Timing Boundary Concert",
        venue="Grand Arena",
        category=EventCategory.CONCERT,
        date_time=fixed_now + timedelta(seconds=delta_seconds),
        ticket_price=Decimal("35.00"),
        seats_available=10,
        created_at=fixed_now - timedelta(days=5),
        updated_at=fixed_now - timedelta(days=5),
    )
    db_session.add(event)
    db_session.flush()

    booking = Booking(
        user_id=standard_user.id,
        event_id=event.id,
        tickets=3,
        unit_price=Decimal("35.00"),
        total_price=Decimal("105.00"),
        booked_at=fixed_now - timedelta(days=2),
        status=initial_status,
        cancelled_at=initial_cancelled_at,
    )
    db_session.add(booking)
    db_session.commit()
    db_session.refresh(booking)

    def _override_booking_service(db: Session = Depends(get_db)) -> BookingService:
        return BookingService(
            event_repo=SQLAlchemyEventRepository(db),
            booking_repo=SQLAlchemyBookingRepository(db),
            clock=lambda: fixed_now,
        )

    app.dependency_overrides[get_booking_service] = _override_booking_service
    try:
        response = client.post(
            f"/api/bookings/{booking.id}/cancel",
            headers=user_auth_headers,
        )
    finally:
        app.dependency_overrides.pop(get_booking_service, None)

    assert response.status_code == expected_status
    data = response.json()

    db_session.expire_all()
    persisted_booking = db_session.get(Booking, booking.id)
    persisted_event = db_session.get(Event, event.id)
    assert persisted_booking is not None
    assert persisted_event is not None

    if expected_code is not None:
        assert data["error_code"] == expected_code
        assert isinstance(data["detail"], str) and len(data["detail"]) > 0
        assert persisted_booking.status == initial_status
        assert persisted_booking.cancelled_at == initial_cancelled_at
        assert persisted_event.seats_available == 10
    else:
        assert data["status"] == "cancelled"
        assert persisted_booking.status == BookingStatus.CANCELLED
        assert persisted_booking.cancelled_at == fixed_now
        assert persisted_event.seats_available == 13


def test_concurrent_double_cancel_restores_seats_exactly_once(tmp_path, monkeypatch):
    """Two concurrent POST /api/bookings/:id/cancel requests restore seats once and reject the second with 409."""
    db_file = tmp_path / "concurrent_cancel.db"
    concurrent_engine = create_engine_for_url(f"sqlite:///{db_file}")
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=concurrent_engine
    )
    Base.metadata.create_all(bind=concurrent_engine)

    with TestingSessionLocal() as setup_db:
        now = datetime.now(timezone.utc)
        owner = User(
            email="concurrent.cancel@example.com",
            full_name="Concurrent Cancel User",
            hashed_password=hash_password("StrongPass123!"),
            role=UserRole.USER,
            created_at=now,
        )
        event = Event(
            event_code="EVT-CONC-CAN-01",
            name="Concurrent Cancel Gala",
            venue="Main Auditorium",
            category=EventCategory.THEATRE,
            date_time=now + timedelta(days=4),
            ticket_price=Decimal("55.00"),
            seats_available=10,
            created_at=now,
            updated_at=now,
        )
        setup_db.add_all([owner, event])
        setup_db.flush()

        booking = Booking(
            user_id=owner.id,
            event_id=event.id,
            tickets=4,
            unit_price=Decimal("55.00"),
            total_price=Decimal("220.00"),
            booked_at=now - timedelta(hours=1),
            status=BookingStatus.CONFIRMED,
            cancelled_at=None,
        )
        setup_db.add(booking)
        setup_db.commit()
        setup_db.refresh(booking)

        booking_id = booking.id
        event_id = event.id
        owner_token = create_access_token(
            user_id=owner.id, email=owner.email, role=owner.role.value
        )

    def _override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    monkeypatch.setattr(main_module, "init_db", lambda: None)
    app.dependency_overrides[get_db] = _override_get_db
    barrier = threading.Barrier(2, timeout=5)

    def _cancel(test_client: TestClient):
        barrier.wait()
        return test_client.post(
            f"/api/bookings/{booking_id}/cancel",
            headers={"Authorization": f"Bearer {owner_token}"},
        )

    try:
        with (
            TestClient(app, raise_server_exceptions=False) as client_a,
            TestClient(app, raise_server_exceptions=False) as client_b,
            ThreadPoolExecutor(max_workers=2) as executor,
        ):
            future_a = executor.submit(_cancel, client_a)
            future_b = executor.submit(_cancel, client_b)
            responses = [future_a.result(), future_b.result()]
    finally:
        app.dependency_overrides.clear()

    try:
        statuses = sorted(resp.status_code for resp in responses)
        assert statuses == [200, 409]

        ok_resp = next(resp for resp in responses if resp.status_code == 200)
        conflict_resp = next(resp for resp in responses if resp.status_code == 409)
        ok_data = ok_resp.json()
        assert ok_data["status"] == "cancelled"
        assert ok_data["tickets"] == 4
        assert isinstance(ok_data["cancelled_at"], str) and ok_data["cancelled_at"].endswith("Z")
        assert conflict_resp.json()["error_code"] == "BOOKING_ALREADY_CANCELLED"

        with TestingSessionLocal() as verify_db:
            persisted_event = verify_db.get(Event, event_id)
            persisted_booking = verify_db.get(Booking, booking_id)
            assert persisted_event is not None
            assert persisted_event.seats_available == 14
            assert persisted_booking is not None
            assert persisted_booking.status == BookingStatus.CANCELLED
            assert persisted_booking.cancelled_at is not None
    finally:
        Base.metadata.drop_all(bind=concurrent_engine)
        concurrent_engine.dispose()
