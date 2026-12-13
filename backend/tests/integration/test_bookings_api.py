"""Integration tests for ticket booking and personal bookings endpoints."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import threading

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

import app.main as main_module
from app.core.database import Base, create_engine_for_url, get_db
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models.booking import Booking
from app.models.event import Event
from app.models.types import BookingStatus, EventCategory, UserRole
from app.models.user import User
from app.repositories.booking_repository import SQLAlchemyBookingRepository
from app.repositories.event_repository import SQLAlchemyEventRepository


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


@pytest.mark.parametrize(
    ("case", "delta_seconds", "expected_status", "expected_code"),
    [
        ("missing_event", None, 404, "EVENT_NOT_FOUND"),
        ("past_1s", -1, 400, "EVENT_IN_PAST"),
        ("exact_now", 0, 400, "EVENT_IN_PAST"),
    ],
)
def test_book_rejects_missing_event_with_404_and_past_event_with_400(
    client,
    db_session,
    user_auth_headers,
    case,
    delta_seconds,
    expected_status,
    expected_code,
):
    """POST /api/events/:id/book rejects unknown events (404) and started/past events (400)."""
    from app.api.dependencies import get_booking_service
    from app.services.booking_service import BookingService

    fixed_now = datetime(2027, 1, 10, 18, 0, 0, tzinfo=timezone.utc)

    def _override_booking_service(db: Session = Depends(get_db)) -> BookingService:
        return BookingService(
            event_repo=SQLAlchemyEventRepository(db),
            booking_repo=SQLAlchemyBookingRepository(db),
            clock=lambda: fixed_now,
        )

    target_id = 999
    if case != "missing_event":
        assert delta_seconds is not None
        event = Event(
            event_code=f"EVT-PAST-{case}",
            name="Past or Started Concert",
            venue="Main Hall",
            category=EventCategory.CONCERT,
            date_time=fixed_now + timedelta(seconds=delta_seconds),
            ticket_price=Decimal("45.00"),
            seats_available=10,
            created_at=fixed_now - timedelta(days=2),
            updated_at=fixed_now - timedelta(days=2),
        )
        db_session.add(event)
        db_session.commit()
        db_session.refresh(event)
        target_id = event.id

    app.dependency_overrides[get_booking_service] = _override_booking_service
    try:
        response = client.post(
            f"/api/events/{target_id}/book",
            json={"tickets": 2},
            headers=user_auth_headers,
        )
    finally:
        app.dependency_overrides.pop(get_booking_service, None)

    assert response.status_code == expected_status
    data = response.json()
    assert data["error_code"] == expected_code
    assert isinstance(data["detail"], str)
    assert len(data["detail"]) > 0

    if case != "missing_event":
        db_session.expire_all()
        persisted = db_session.get(Event, target_id)
        assert persisted is not None
        assert persisted.seats_available == 10
        assert db_session.scalar(select(Booking.id).limit(1)) is None


def test_book_rejects_over_capacity_or_sold_out_with_409_and_allows_exact_last_seats(
    client, db_session, standard_user, user_auth_headers
):
    """POST /api/events/:id/book rejects > seats_available (409), allows exact last seats (201), and rejects sold-out (409)."""
    from app.api.dependencies import get_booking_service
    from app.services.booking_service import BookingService

    fixed_now = datetime(2027, 1, 10, 18, 0, 0, tzinfo=timezone.utc)
    event = Event(
        event_code="EVT-CAP-01",
        name="Intimate Acoustic Night",
        venue="Jazz Lounge",
        category=EventCategory.CONCERT,
        date_time=fixed_now + timedelta(days=5),
        ticket_price=Decimal("25.00"),
        seats_available=3,
        created_at=fixed_now - timedelta(days=1),
        updated_at=fixed_now - timedelta(days=1),
    )
    db_session.add(event)
    db_session.commit()
    db_session.refresh(event)

    def _override_booking_service(db: Session = Depends(get_db)) -> BookingService:
        return BookingService(
            event_repo=SQLAlchemyEventRepository(db),
            booking_repo=SQLAlchemyBookingRepository(db),
            clock=lambda: fixed_now,
        )

    app.dependency_overrides[get_booking_service] = _override_booking_service
    try:
        over_resp = client.post(
            f"/api/events/{event.id}/book",
            json={"tickets": 4},
            headers=user_auth_headers,
        )
        assert over_resp.status_code == 409
        over_data = over_resp.json()
        assert over_data["error_code"] == "INSUFFICIENT_SEATS"
        assert isinstance(over_data["detail"], str) and len(over_data["detail"]) > 0

        db_session.expire_all()
        assert db_session.get(Event, event.id).seats_available == 3
        assert db_session.scalar(select(Booking.id).limit(1)) is None

        exact_resp = client.post(
            f"/api/events/{event.id}/book",
            json={"tickets": 3},
            headers=user_auth_headers,
        )
        assert exact_resp.status_code == 201
        exact_data = exact_resp.json()
        assert isinstance(exact_data["id"], int) and exact_data["id"] >= 1
        assert exact_data["user_id"] == standard_user.id
        assert exact_data["event_id"] == event.id
        assert exact_data["tickets"] == 3
        assert exact_data["unit_price"] == 25.0
        assert exact_data["total_price"] == 75.0
        assert exact_data["booked_at"] == fixed_now.isoformat().replace("+00:00", "Z")
        assert exact_data["status"] == "confirmed"
        assert exact_data["cancelled_at"] is None
        assert exact_data["user"] == {
            "id": standard_user.id,
            "email": standard_user.email,
            "full_name": standard_user.full_name,
        }
        assert exact_data["event"] == {
            "id": event.id,
            "event_code": "EVT-CAP-01",
            "name": "Intimate Acoustic Night",
            "venue": "Jazz Lounge",
            "category": "concert",
            "date_time": (fixed_now + timedelta(days=5))
            .isoformat()
            .replace("+00:00", "Z"),
            "ticket_price": 25.0,
        }

        db_session.expire_all()
        assert db_session.get(Event, event.id).seats_available == 0

        sold_out_resp = client.post(
            f"/api/events/{event.id}/book",
            json={"tickets": 1},
            headers=user_auth_headers,
        )
        assert sold_out_resp.status_code == 409
        sold_out_data = sold_out_resp.json()
        assert sold_out_data["error_code"] == "INSUFFICIENT_SEATS"
        assert isinstance(sold_out_data["detail"], str) and len(sold_out_data["detail"]) > 0

        db_session.expire_all()
        assert db_session.get(Event, event.id).seats_available == 0
    finally:
        app.dependency_overrides.pop(get_booking_service, None)


def test_book_snapshots_decimal_total_price_immutably_and_allows_admin_booking(
    client, db_session, admin_user, admin_auth_headers, user_auth_headers
):
    """POST /api/events/:id/book allows admin bookings and snapshots unit_price/total_price immutably."""
    future_dt = datetime.now(timezone.utc) + timedelta(days=10)
    future_iso = future_dt.isoformat().replace("+00:00", "Z")
    event = Event(
        event_code="EVT-SNAP-01",
        name="Decimal Price Symphony",
        venue="Grand Theatre",
        category=EventCategory.THEATRE,
        date_time=future_dt,
        ticket_price=Decimal("19.99"),
        seats_available=10,
        created_at=datetime.now(timezone.utc) - timedelta(days=1),
        updated_at=datetime.now(timezone.utc) - timedelta(days=1),
    )
    db_session.add(event)
    db_session.commit()
    db_session.refresh(event)

    first_resp = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 3},
        headers=admin_auth_headers,
    )
    assert first_resp.status_code == 201
    first_data = first_resp.json()
    first_booking_id = first_data["id"]
    assert first_data["user_id"] == admin_user.id
    assert first_data["user"]["email"] == admin_user.email
    assert first_data["tickets"] == 3
    assert first_data["unit_price"] == 19.99
    assert first_data["total_price"] == 59.97

    update_resp = client.put(
        f"/api/events/{event.id}",
        json={
            "event_code": "EVT-SNAP-01",
            "name": "Decimal Price Symphony",
            "venue": "Grand Theatre",
            "category": "theatre",
            "date_time": future_iso,
            "ticket_price": 99.99,
            "seats_available": 7,
        },
        headers=admin_auth_headers,
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["ticket_price"] == 99.99

    db_session.expire_all()
    persisted_first = db_session.get(Booking, first_booking_id)
    assert persisted_first is not None
    assert persisted_first.unit_price == Decimal("19.99")
    assert persisted_first.total_price == Decimal("59.97")

    second_resp = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 1},
        headers=user_auth_headers,
    )
    assert second_resp.status_code == 201
    second_data = second_resp.json()
    assert second_data["unit_price"] == 99.99
    assert second_data["total_price"] == 99.99

    db_session.expire_all()
    persisted_first_after = db_session.get(Booking, first_booking_id)
    assert persisted_first_after is not None
    assert persisted_first_after.unit_price == Decimal("19.99")
    assert persisted_first_after.total_price == Decimal("59.97")

    admin_bookings_resp = client.get("/api/bookings/me", headers=admin_auth_headers)
    assert admin_bookings_resp.status_code == 200
    matching_booking = next(
        item for item in admin_bookings_resp.json() if item["id"] == first_booking_id
    )
    assert matching_booking["unit_price"] == 19.99
    assert matching_booking["total_price"] == 59.97
    assert matching_booking["event"]["ticket_price"] == 99.99


def test_concurrent_bookings_do_not_oversell_available_seats(tmp_path, monkeypatch):
    """Two concurrent POST /api/events/:id/book requests cannot oversell remaining seats."""
    db_file = tmp_path / "concurrent_bookings.db"
    concurrent_engine = create_engine_for_url(f"sqlite:///{db_file}")
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=concurrent_engine
    )
    Base.metadata.create_all(bind=concurrent_engine)

    with TestingSessionLocal() as setup_db:
        now = datetime.now(timezone.utc)
        user_a = User(
            email="concurrent.a@example.com",
            full_name="Concurrent User A",
            hashed_password=hash_password("StrongPass123!"),
            role=UserRole.USER,
            created_at=now,
        )
        user_b = User(
            email="concurrent.b@example.com",
            full_name="Concurrent User B",
            hashed_password=hash_password("StrongPass123!"),
            role=UserRole.USER,
            created_at=now,
        )
        event = Event(
            event_code="EVT-CONC-01",
            name="Limited VIP Showcase",
            venue="Club Blue",
            category=EventCategory.CONCERT,
            date_time=now + timedelta(days=3),
            ticket_price=Decimal("40.00"),
            seats_available=3,
            created_at=now,
            updated_at=now,
        )
        setup_db.add_all([user_a, user_b, event])
        setup_db.commit()
        setup_db.refresh(user_a)
        setup_db.refresh(user_b)
        setup_db.refresh(event)

        event_id = event.id
        token_a = create_access_token(
            user_id=user_a.id, email=user_a.email, role=user_a.role.value
        )
        token_b = create_access_token(
            user_id=user_b.id, email=user_b.email, role=user_b.role.value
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

    def _book_two(test_client: TestClient, token: str):
        barrier.wait()
        return test_client.post(
            f"/api/events/{event_id}/book",
            json={"tickets": 2},
            headers={"Authorization": f"Bearer {token}"},
        )

    try:
        with (
            TestClient(app, raise_server_exceptions=False) as client_a,
            TestClient(app, raise_server_exceptions=False) as client_b,
            ThreadPoolExecutor(max_workers=2) as executor,
        ):
            future_a = executor.submit(_book_two, client_a, token_a)
            future_b = executor.submit(_book_two, client_b, token_b)
            responses = [future_a.result(), future_b.result()]
    finally:
        app.dependency_overrides.clear()

    try:
        statuses = sorted(resp.status_code for resp in responses)
        assert statuses == [201, 409]

        created_resp = next(resp for resp in responses if resp.status_code == 201)
        conflict_resp = next(resp for resp in responses if resp.status_code == 409)
        assert created_resp.json()["tickets"] == 2
        assert created_resp.json()["status"] == "confirmed"
        assert conflict_resp.json()["error_code"] == "INSUFFICIENT_SEATS"

        with TestingSessionLocal() as verify_db:
            persisted_event = verify_db.get(Event, event_id)
            assert persisted_event is not None
            assert persisted_event.seats_available == 1
            persisted_bookings = list(verify_db.scalars(select(Booking)).all())
            assert len(persisted_bookings) == 1
            assert persisted_bookings[0].tickets == 2
            assert persisted_bookings[0].status == BookingStatus.CONFIRMED
    finally:
        Base.metadata.drop_all(bind=concurrent_engine)
        concurrent_engine.dispose()


def test_get_my_bookings_returns_only_current_user_ordered_newest_first(
    client, db_session, standard_user, admin_user, user_auth_headers
):
    """GET /api/bookings/me returns only caller's confirmed/cancelled bookings ordered booked_at DESC, id DESC."""
    base_time = datetime(2027, 1, 10, 18, 0, 0, tzinfo=timezone.utc)
    past_event = Event(
        event_code="EVT-HIST-01",
        name="Archived Jazz Night",
        venue="Old Hall",
        category=EventCategory.CONCERT,
        date_time=base_time - timedelta(days=5),
        ticket_price=Decimal("30.00"),
        seats_available=20,
        created_at=base_time - timedelta(days=10),
        updated_at=base_time - timedelta(days=10),
    )
    upcoming_event = Event(
        event_code="EVT-UP-01",
        name="Future Tech Conf",
        venue="Expo Center",
        category=EventCategory.CONFERENCE,
        date_time=base_time + timedelta(days=10),
        ticket_price=Decimal("60.00"),
        seats_available=50,
        created_at=base_time - timedelta(days=2),
        updated_at=base_time - timedelta(days=2),
    )
    empty_user = User(
        email="empty.bookings@example.com",
        full_name="Empty Bookings User",
        hashed_password=hash_password("StrongPass123!"),
        role=UserRole.USER,
        created_at=base_time,
    )
    db_session.add_all([past_event, upcoming_event, empty_user])
    db_session.flush()

    older_confirmed = Booking(
        user_id=standard_user.id,
        event_id=past_event.id,
        tickets=1,
        unit_price=Decimal("30.00"),
        total_price=Decimal("30.00"),
        booked_at=base_time - timedelta(hours=2),
        status=BookingStatus.CONFIRMED,
        cancelled_at=None,
    )
    tie_older_id_cancelled = Booking(
        user_id=standard_user.id,
        event_id=upcoming_event.id,
        tickets=2,
        unit_price=Decimal("60.00"),
        total_price=Decimal("120.00"),
        booked_at=base_time,
        status=BookingStatus.CANCELLED,
        cancelled_at=base_time + timedelta(minutes=15),
    )
    db_session.add_all([older_confirmed, tie_older_id_cancelled])
    db_session.flush()

    tie_newer_id_confirmed = Booking(
        user_id=standard_user.id,
        event_id=upcoming_event.id,
        tickets=3,
        unit_price=Decimal("60.00"),
        total_price=Decimal("180.00"),
        booked_at=base_time,
        status=BookingStatus.CONFIRMED,
        cancelled_at=None,
    )
    other_user_booking = Booking(
        user_id=admin_user.id,
        event_id=upcoming_event.id,
        tickets=1,
        unit_price=Decimal("60.00"),
        total_price=Decimal("60.00"),
        booked_at=base_time + timedelta(hours=1),
        status=BookingStatus.CONFIRMED,
        cancelled_at=None,
    )
    db_session.add_all([tie_newer_id_confirmed, other_user_booking])
    db_session.commit()

    empty_token = create_access_token(
        user_id=empty_user.id, email=empty_user.email, role=empty_user.role.value
    )
    empty_resp = client.get(
        "/api/bookings/me", headers={"Authorization": f"Bearer {empty_token}"}
    )
    assert empty_resp.status_code == 200
    assert empty_resp.json() == []

    response = client.get("/api/bookings/me", headers=user_auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert [item["id"] for item in data] == [
        tie_newer_id_confirmed.id,
        tie_older_id_cancelled.id,
        older_confirmed.id,
    ]
    assert all(item["user_id"] == standard_user.id for item in data)
    assert [item["status"] for item in data] == ["confirmed", "cancelled", "confirmed"]
    assert data[0]["cancelled_at"] is None
    assert data[1]["cancelled_at"] == "2027-01-10T18:15:00Z"
    assert data[2]["event"]["event_code"] == "EVT-HIST-01"
    assert data[1]["user"] == {
        "id": standard_user.id,
        "email": standard_user.email,
        "full_name": standard_user.full_name,
    }


def test_rebooking_restored_seats_succeeds_for_new_user_after_cancellation(
    client, db_session, user_auth_headers
):
    """After a full-capacity booking is cancelled, restored seats can be booked by another user."""
    now = datetime.now(timezone.utc)
    second_user = User(
        email="rebooker@example.com",
        full_name="Second Rebooking User",
        hashed_password=hash_password("StrongPass123!"),
        role=UserRole.USER,
        created_at=now,
    )
    event = Event(
        event_code="EVT-REBOOK-01",
        name="Rebookable Showcase",
        venue="Intimate Room",
        category=EventCategory.CONCERT,
        date_time=now + timedelta(days=5),
        ticket_price=Decimal("45.00"),
        seats_available=2,
        created_at=now - timedelta(days=1),
        updated_at=now - timedelta(days=1),
    )
    db_session.add_all([second_user, event])
    db_session.commit()
    db_session.refresh(second_user)
    db_session.refresh(event)

    second_token = create_access_token(
        user_id=second_user.id, email=second_user.email, role=second_user.role.value
    )
    second_user_headers = {"Authorization": f"Bearer {second_token}"}

    first_book_resp = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 2},
        headers=user_auth_headers,
    )
    assert first_book_resp.status_code == 201
    first_booking_id = first_book_resp.json()["id"]

    db_session.expire_all()
    assert db_session.get(Event, event.id).seats_available == 0

    blocked_resp = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 2},
        headers=second_user_headers,
    )
    assert blocked_resp.status_code == 409
    assert blocked_resp.json()["error_code"] == "INSUFFICIENT_SEATS"

    cancel_resp = client.post(
        f"/api/bookings/{first_booking_id}/cancel",
        headers=user_auth_headers,
    )
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "cancelled"

    db_session.expire_all()
    assert db_session.get(Event, event.id).seats_available == 2

    rebook_resp = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 2},
        headers=second_user_headers,
    )
    assert rebook_resp.status_code == 201
    rebook_data = rebook_resp.json()
    assert rebook_data["user_id"] == second_user.id
    assert rebook_data["tickets"] == 2
    assert rebook_data["status"] == "confirmed"

    db_session.expire_all()
    assert db_session.get(Event, event.id).seats_available == 0
