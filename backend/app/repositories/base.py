"""Repository protocol abstractions for Dependency Inversion (DIP)."""

from datetime import datetime
from typing import Protocol

from app.models.types import UserRole
from app.models.user import User


class UserRepositoryProtocol(Protocol):
    """Persistence boundary for `User` entities."""

    def get_by_id(self, user_id: int) -> User | None:
        """Return a `User` by primary key, or None."""
        ...

    def get_by_email(self, email: str) -> User | None:
        """Return a `User` matching email case-insensitively, or None."""
        ...

    def create(
        self,
        *,
        email: str,
        full_name: str,
        hashed_password: str,
        role: UserRole,
        created_at: datetime,
    ) -> User:
        """Persist and return a new `User` entity."""
        ...
