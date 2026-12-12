"""Integration tests for event management endpoints (/api/events/*)."""

from datetime import datetime, timezone

from app.core.security import create_access_token
from app.models.types import UserRole
from app.models.user import User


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
