"""Integration tests for authentication endpoints (/api/auth/*)."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.core.config import get_settings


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


def test_register_rejects_duplicate_email_case_insensitively_with_409(client):
    """POST /api/auth/register rejects duplicate email (case-insensitive) with 409."""
    first_payload = {
        "email": "alice@example.com",
        "full_name": "Alice One",
        "password": "StrongPassword123!",
    }
    first_response = client.post("/api/auth/register", json=first_payload)
    assert first_response.status_code == 201

    duplicate_payload = {
        "email": "  ALICE@EXAMPLE.COM  ",
        "full_name": "Alice Two",
        "password": "AnotherStrongPassword123!",
    }
    response = client.post("/api/auth/register", json=duplicate_payload)

    assert response.status_code == 409
    data = response.json()
    assert data["error_code"] == "DUPLICATE_EMAIL"
    assert isinstance(data["detail"], str)
    assert len(data["detail"]) > 0


def test_login_matches_email_case_insensitively_and_issues_hs256_jwt(client):
    """POST /api/auth/login matches email case-insensitively and returns HS256 JWT."""
    register_response = client.post(
        "/api/auth/register",
        json={
            "email": "alice@example.com",
            "full_name": "Alice Smith",
            "password": "StrongPassword123!",
        },
    )
    assert register_response.status_code == 201
    registered_user = register_response.json()

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "  ALICE@EXAMPLE.COM  ",
            "password": "StrongPassword123!",
        },
    )

    assert login_response.status_code == 200
    data = login_response.json()
    assert data["token_type"] == "bearer"
    assert isinstance(data["access_token"], str)
    assert data["user"]["id"] == registered_user["id"]
    assert data["user"]["email"] == "alice@example.com"
    assert data["user"]["full_name"] == "Alice Smith"
    assert data["user"]["role"] == "user"
    assert "created_at" in data["user"]
    assert "password" not in data["user"]
    assert "hashed_password" not in data["user"]

    settings = get_settings()
    claims = jwt.decode(
        data["access_token"],
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
    )
    assert claims["sub"] == str(registered_user["id"])
    assert claims["email"] == "alice@example.com"
    assert claims["role"] == "user"
    assert isinstance(claims["iat"], int)
    assert isinstance(claims["exp"], int)
    assert claims["exp"] > claims["iat"]


def test_login_returns_identical_401_for_unknown_email_and_wrong_password(client):
    """POST /api/auth/login returns identical 401 INVALID_CREDENTIALS for unknown email and wrong password."""
    register_response = client.post(
        "/api/auth/register",
        json={
            "email": "alice@example.com",
            "full_name": "Alice Smith",
            "password": "StrongPassword123!",
        },
    )
    assert register_response.status_code == 201

    unknown_email_resp = client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "StrongPassword123!"},
    )
    wrong_pw_resp = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "WrongPassword999!"},
    )

    assert unknown_email_resp.status_code == 401
    assert wrong_pw_resp.status_code == 401
    unknown_body = unknown_email_resp.json()
    wrong_pw_body = wrong_pw_resp.json()
    assert unknown_body["error_code"] == "INVALID_CREDENTIALS"
    assert wrong_pw_body["error_code"] == "INVALID_CREDENTIALS"
    assert isinstance(unknown_body["detail"], str)
    assert len(unknown_body["detail"]) > 0
    assert unknown_body == wrong_pw_body


@pytest.mark.parametrize(
    "case",
    [
        "missing_header",
        "non_bearer_scheme",
        "malformed_jwt",
        "tampered_signature",
        "expired_jwt",
        "unknown_user_sub",
    ],
)
def test_protected_endpoint_rejects_missing_malformed_or_expired_jwt_with_401(
    client, case
):
    """Protected endpoints reject missing, malformed, tampered, expired, or orphan JWTs with 401."""
    settings = get_settings()
    now = datetime.now(timezone.utc)

    headers: dict[str, str] = {}
    if case == "non_bearer_scheme":
        headers = {"Authorization": "Basic dXNlcjpwYXNz"}
    elif case == "malformed_jwt":
        headers = {"Authorization": "Bearer not.a.jwt"}
    elif case == "tampered_signature":
        token = jwt.encode(
            {
                "sub": "1",
                "email": "alice@example.com",
                "role": "user",
                "iat": int(now.timestamp()),
                "exp": int((now + timedelta(minutes=15)).timestamp()),
            },
            "wrong-secret-key-at-least-32-bytes-long",
            algorithm=settings.JWT_ALGORITHM,
        )
        headers = {"Authorization": f"Bearer {token}"}
    elif case == "expired_jwt":
        token = jwt.encode(
            {
                "sub": "1",
                "email": "alice@example.com",
                "role": "user",
                "iat": int((now - timedelta(minutes=20)).timestamp()),
                "exp": int((now - timedelta(seconds=10)).timestamp()),
            },
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM,
        )
        headers = {"Authorization": f"Bearer {token}"}
    elif case == "unknown_user_sub":
        token = jwt.encode(
            {
                "sub": "99999",
                "email": "ghost@example.com",
                "role": "user",
                "iat": int(now.timestamp()),
                "exp": int((now + timedelta(minutes=15)).timestamp()),
            },
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM,
        )
        headers = {"Authorization": f"Bearer {token}"}

    response = client.get("/api/bookings/me", headers=headers)

    assert response.status_code == 401
    data = response.json()
    assert data["error_code"] == "UNAUTHORIZED"
    assert isinstance(data["detail"], str)
    assert len(data["detail"]) > 0
