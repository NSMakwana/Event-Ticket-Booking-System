"""Authentication business service."""

from collections.abc import Callable
from datetime import datetime, timezone

from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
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
        password_verifier: Callable[[str, str], bool] = verify_password,
        token_issuer: Callable[..., str] = create_access_token,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._user_repo = user_repo
        self._password_hasher = password_hasher
        self._password_verifier = password_verifier
        self._token_issuer = token_issuer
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

    def login(self, *, email: str, password: str) -> tuple[str, User]:
        """Authenticate an existing user and issue an HS256 JWT access token."""
        user = self._user_repo.get_by_email(email.strip().lower())
        if user is None or not self._password_verifier(password, user.hashed_password):
            raise UnauthorizedError(
                "Invalid email or password.",
                error_code="INVALID_CREDENTIALS",
            )
        access_token = self._token_issuer(
            user_id=user.id,
            email=user.email,
            role=user.role.value,
            now=self._clock(),
        )
        return access_token, user
