"""Integration tests for authentication endpoints (/api/auth/*)."""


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
