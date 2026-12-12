"""Authentication business service."""

from collections.abc import Callable
from datetime import datetime, timezone

from app.core.exceptions import ConflictError
from app.core.security import hash_password
from app.models.types import UserRole
from app.models.user import User
from app.repositories.base import UserRepositoryProtocol


def _utc_now() -> datetime:
    """Return current timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class AuthService:
    """Orchestrates authentication domain rules independent of HTTP transport."""

    def __init__(
        self,
        user_repo: UserRepositoryProtocol,
        password_hasher: Callable[[str], str] = hash_password,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._user_repo = user_repo
        self._password_hasher = password_hasher
        self._clock = clock

    def register(self, *, email: str, full_name: str, password: str) -> User:
        """Register a new standard user with normalized email and hashed password."""
        normalized_email = email.strip().lower()
        if self._user_repo.get_by_email(normalized_email) is not None:
            raise ConflictError(
                "An account with this email already exists.",
                error_code="DUPLICATE_EMAIL",
            )
        normalized_name = full_name.strip()
        hashed_password = self._password_hasher(password)
        return self._user_repo.create(
            email=normalized_email,
            full_name=normalized_name,
            hashed_password=hashed_password,
            role=UserRole.USER,
            created_at=self._clock(),
        )
