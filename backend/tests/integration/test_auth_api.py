"""Integration tests for authentication endpoints (/api/auth/*)."""

import pytest


def test_register_normalizes_email_assigns_user_role_and_omits_password(client):
    """POST /api/auth/register normalizes email, assigns role='user', and hides password."""
    payload = {
        "email": "  Alice.Smith@Example.COM  ",
        "full_name": "Alice Smith",
        "password": "StrongPassword123!",
    }

    response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert isinstance(data["id"], int)
    assert data["id"] >= 1
    assert data["email"] == "alice.smith@example.com"
    assert data["full_name"] == "Alice Smith"
    assert data["role"] == "user"
    assert "created_at" in data
    assert "password" not in data
    assert "hashed_password" not in data


def test_register_rejects_role_mass_assignment_with_422(client):
    """POST /api/auth/register rejects unexpected `role` field with 422 VALIDATION_ERROR."""
    payload = {
        "email": "attacker@example.com",
        "full_name": "Mallory Attacker",
        "password": "StrongPassword123!",
        "role": "admin",
    }

    response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 422
    data = response.json()
    assert data["error_code"] == "VALIDATION_ERROR"
    assert isinstance(data["detail"], str)
    assert isinstance(data["errors"], list)
    assert len(data["errors"]) >= 1
    assert any("role" in err["field"] for err in data["errors"])


@pytest.mark.parametrize(
    "overrides",
    [
        {"password": "        "},
        {"password": "abc123"},
        {"full_name": "   "},
    ],
    ids=["whitespace_password", "short_password", "blank_full_name"],
)
def test_register_rejects_whitespace_only_password_or_short_password_with_422(
    client, overrides
):
    """POST /api/auth/register rejects whitespace/short password or blank full_name."""
    payload = {
        "email": "valid@example.com",
        "full_name": "Valid User",
        "password": "StrongPassword123!",
        **overrides,
    }

    response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 422
    data = response.json()
    assert data["error_code"] == "VALIDATION_ERROR"
    assert isinstance(data["detail"], str)
    assert isinstance(data["errors"], list)
    assert len(data["errors"]) >= 1
