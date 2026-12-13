"""Integration tests for global validation, routing, and authorization guards."""

from datetime import datetime, timedelta, timezone

import pytest

from app.core.security import create_access_token
from app.models.types import UserRole
from app.models.user import User


def _standard_user_headers(client) -> dict[str, str]:
    """Register and authenticate a standard `user` role account."""
    client.post(
        "/api/auth/register",
        json={
            "email": "standard@example.com",
            "full_name": "Standard User",
            "password": "StrongPassword123!",
        },
    )
    login_resp = client.post(
        "/api/auth/login",
        json={
            "email": "standard@example.com",
            "password": "StrongPassword123!",
        },
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.parametrize(
    ("method", "path", "payload_kind"),
    [
        ("POST", "/api/events", "event"),
        ("PUT", "/api/events/1", "event"),
        ("DELETE", "/api/events/1", None),
        ("POST", "/api/events/1/add-seats", "add_seats"),
    ],
    ids=["create_event", "update_event", "delete_event", "add_seats"],
)
def test_admin_endpoints_reject_standard_user_role_with_403(
    client, method, path, payload_kind
):
    """Admin-only endpoints reject authenticated `role='user'` callers with 403 ADMIN_REQUIRED."""
    headers = _standard_user_headers(client)
    future_iso = (
        (datetime.now(timezone.utc) + timedelta(days=7))
        .isoformat()
        .replace("+00:00", "Z")
    )

    kwargs: dict[str, object] = {"headers": headers}
    if payload_kind == "event":
        kwargs["json"] = {
            "event_code": "EVT-2027-001",
            "name": "Tech Summit",
            "venue": "Main Arena",
            "category": "conference",
            "date_time": future_iso,
            "ticket_price": 50.0,
            "seats_available": 100,
        }
    elif payload_kind == "add_seats":
        kwargs["json"] = {"seats": 10}

    response = client.request(method, path, **kwargs)

    assert response.status_code == 403
    data = response.json()
    assert data["error_code"] == "ADMIN_REQUIRED"
    assert isinstance(data["detail"], str)
    assert len(data["detail"]) > 0


def _seed_auth_headers(db_session, role: UserRole) -> dict[str, str]:
    """Seed a user with the requested role directly and return Bearer auth headers."""
    user = User(
        email=f"{role.value}@example.com",
        full_name=f"Test {role.value.title()}",
        hashed_password="not-used-for-token-auth",
        role=role,
        created_at=datetime.now(timezone.utc),
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    token = create_access_token(user_id=user.id, email=user.email, role=user.role.value)
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.parametrize("bad_id", ["0", "-1", "abc"])
@pytest.mark.parametrize(
    ("method", "path_template", "payload_kind", "role"),
    [
        ("PUT", "/api/events/{id}", "event", UserRole.ADMIN),
        ("DELETE", "/api/events/{id}", None, UserRole.ADMIN),
        ("POST", "/api/events/{id}/add-seats", "add_seats", UserRole.ADMIN),
        ("POST", "/api/events/{id}/book", "book", UserRole.USER),
        ("POST", "/api/bookings/{id}/cancel", None, UserRole.USER),
    ],
    ids=["update_event", "delete_event", "add_seats", "book_event", "cancel_booking"],
)
def test_path_id_rejects_zero_negative_and_non_integer_with_422(
    client, db_session, method, path_template, payload_kind, role, bad_id
):
    """Path `:id` parameters reject 0, negative integers, and non-integers with 422 VALIDATION_ERROR."""
    headers = _seed_auth_headers(db_session, role)
    future_iso = (
        (datetime.now(timezone.utc) + timedelta(days=7))
        .isoformat()
        .replace("+00:00", "Z")
    )

    kwargs: dict[str, object] = {"headers": headers}
    if payload_kind == "event":
        kwargs["json"] = {
            "event_code": "EVT-2027-001",
            "name": "Tech Summit",
            "venue": "Main Arena",
            "category": "conference",
            "date_time": future_iso,
            "ticket_price": 50.0,
            "seats_available": 100,
        }
    elif payload_kind == "add_seats":
        kwargs["json"] = {"seats": 10}
    elif payload_kind == "book":
        kwargs["json"] = {"tickets": 1}

    path = path_template.format(id=bad_id)
    response = client.request(method, path, **kwargs)

    assert response.status_code == 422
    data = response.json()
    assert data["error_code"] == "VALIDATION_ERROR"
    assert isinstance(data["detail"], str)
    assert isinstance(data["errors"], list)
    assert len(data["errors"]) >= 1


def test_events_search_route_not_shadowed_by_event_id_route(client):
    """GET /api/events/search resolves as public search route (200 list), not /{event_id}."""
    response = client.get("/api/events/search")

    assert response.status_code == 200
    assert response.json() == []


def test_cors_preflight_allows_vercel_subdomains_and_rejects_unknown_origin(client):
    """CORSMiddleware allows any https://*.vercel.app preview/prod origin on OPTIONS preflight."""
    allowed_origin = "https://event-ticket-preview-123.vercel.app"
    preflight_ok = client.options(
        "/api/events",
        headers={
            "Origin": allowed_origin,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "Authorization,Content-Type",
        },
    )
    assert preflight_ok.status_code == 200
    assert preflight_ok.headers.get("access-control-allow-origin") == allowed_origin
    assert preflight_ok.headers.get("access-control-allow-credentials") == "true"

    preflight_denied = client.options(
        "/api/events",
        headers={
            "Origin": "https://untrusted.example.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert preflight_denied.status_code == 400
    assert "access-control-allow-origin" not in preflight_denied.headers
