"""Repository protocol abstractions for Dependency Inversion (DIP)."""

from datetime import datetime
from typing import Protocol

from app.models.types import UserRole
from app.models.user import User


class UserRepositoryProtocol(Protocol):
    """Persistence boundary for `User` entities."""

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
