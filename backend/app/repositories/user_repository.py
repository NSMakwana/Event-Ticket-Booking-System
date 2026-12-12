"""SQLAlchemy repository implementation for `User` persistence."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.models.types import UserRole
from app.models.user import User


class SQLAlchemyUserRepository:
    """Data-access repository for `User` entities backed by SQLAlchemy."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def create(
        self,
        *,
        email: str,
        full_name: str,
        hashed_password: str,
        role: UserRole,
        created_at: datetime,
    ) -> User:
        """Insert and commit a new `User` row."""
        user = User(
            email=email,
            full_name=full_name,
            hashed_password=hashed_password,
            role=role,
            created_at=created_at,
        )
        self._db.add(user)
        self._db.commit()
        self._db.refresh(user)
        return user
