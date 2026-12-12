"""Integration tests for global validation, routing, and authorization guards."""

from datetime import datetime, timedelta, timezone

import pytest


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
