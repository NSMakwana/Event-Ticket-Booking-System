"""Unit tests for AuthService using an in-memory fake UserRepository."""

from datetime import datetime, timezone

import pytest

from app.core.exceptions import ConflictError, UnauthorizedError
from app.models.types import UserRole
from app.models.user import User
from app.services.auth_service import AuthService


class FakeUserRepository:
    """In-memory implementation of UserRepositoryProtocol for isolated unit testing."""

    def __init__(self) -> None:
        self._users: list[User] = []
        self._next_id = 1

    def get_by_id(self, user_id: int) -> User | None:
        return next((user for user in self._users if user.id == user_id), None)

    def get_by_email(self, email: str) -> User | None:
        target = email.strip().lower()
        return next((user for user in self._users if user.email.lower() == target), None)

    def create(
        self,
        *,
        email: str,
        full_name: str,
        hashed_password: str,
        role: UserRole,
        created_at: datetime,
    ) -> User:
        user = User(
            id=self._next_id,
            email=email,
            full_name=full_name,
            hashed_password=hashed_password,
            role=role,
            created_at=created_at,
        )
        self._next_id += 1
        self._users.append(user)
        return user


def test_auth_service_register_normalizes_assigns_user_role_and_uses_clock():
    """AuthService.register normalizes inputs, forces UserRole.USER, and uses injected clock."""
    fixed_now = datetime(2026, 12, 12, 9, 0, 0, tzinfo=timezone.utc)
    repo = FakeUserRepository()
    service = AuthService(
        user_repo=repo,
        password_hasher=lambda raw: f"hashed:{raw}",
        clock=lambda: fixed_now,
    )

    created = service.register(
        email="  Alice@Example.COM  ",
        full_name="  Alice Smith  ",
        password="StrongPassword123!",
    )

    assert created.id == 1
    assert created.email == "alice@example.com"
    assert created.full_name == "Alice Smith"
    assert created.hashed_password == "hashed:StrongPassword123!"
    assert created.role == UserRole.USER
    assert created.created_at == fixed_now


def test_auth_service_register_raises_conflict_on_case_insensitive_duplicate():
    """AuthService.register raises ConflictError('DUPLICATE_EMAIL') on duplicate email."""
    repo = FakeUserRepository()
    service = AuthService(
        user_repo=repo,
        password_hasher=lambda raw: f"hashed:{raw}",
    )
    service.register(
        email="alice@example.com",
        full_name="Alice One",
        password="StrongPassword123!",
    )

    with pytest.raises(ConflictError) as exc_info:
        service.register(
            email="  ALICE@EXAMPLE.COM  ",
            full_name="Alice Two",
            password="AnotherPassword123!",
        )

    assert exc_info.value.error_code == "DUPLICATE_EMAIL"
    assert exc_info.value.status_code == 409


def test_auth_service_login_rejects_unknown_email_and_wrong_password():
    """AuthService.login raises identical UnauthorizedError for unknown user and wrong password."""
    repo = FakeUserRepository()
    service = AuthService(
        user_repo=repo,
        password_hasher=lambda raw: f"hashed:{raw}",
        password_verifier=lambda plain, hashed: hashed == f"hashed:{plain}",
    )
    service.register(
        email="alice@example.com",
        full_name="Alice",
        password="StrongPassword123!",
    )

    with pytest.raises(UnauthorizedError) as unknown_exc:
        service.login(email="nobody@example.com", password="StrongPassword123!")

    with pytest.raises(UnauthorizedError) as wrong_pw_exc:
        service.login(email="alice@example.com", password="WrongPassword!")

    assert unknown_exc.value.error_code == "INVALID_CREDENTIALS"
    assert wrong_pw_exc.value.error_code == "INVALID_CREDENTIALS"
    assert unknown_exc.value.message == wrong_pw_exc.value.message


def test_auth_service_login_issues_token_with_clock_for_valid_credentials():
    """AuthService.login passes user claims and injected clock to token_issuer."""
    fixed_now = datetime(2026, 12, 12, 10, 30, 0, tzinfo=timezone.utc)
    captured: dict[str, object] = {}

    def _fake_issuer(*, user_id: int, email: str, role: str, now: datetime) -> str:
        captured.update({"user_id": user_id, "email": email, "role": role, "now": now})
        return "fake-jwt-token"

    repo = FakeUserRepository()
    service = AuthService(
        user_repo=repo,
        password_hasher=lambda raw: f"hashed:{raw}",
        password_verifier=lambda plain, hashed: hashed == f"hashed:{plain}",
        token_issuer=_fake_issuer,
        clock=lambda: fixed_now,
    )
    service.register(
        email="alice@example.com",
        full_name="Alice",
        password="StrongPassword123!",
    )

    token, user = service.login(email="  ALICE@EXAMPLE.COM ", password="StrongPassword123!")

    assert token == "fake-jwt-token"
    assert user.email == "alice@example.com"
    assert captured == {
        "user_id": 1,
        "email": "alice@example.com",
        "role": "user",
        "now": fixed_now,
    }
