"""SQLAlchemy repository implementation for `User` persistence."""

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.models.types import UserRole
from app.models.user import User


class SQLAlchemyUserRepository:
    """Data-access repository for `User` entities backed by SQLAlchemy."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_id(self, user_id: int) -> User | None:
        """Fetch a user by primary key."""
        return self._db.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        """Fetch a user matching `email` case-insensitively."""
        stmt = select(User).where(func.lower(User.email) == email.strip().lower())
        return self._db.scalar(stmt)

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
        try:
            self._db.commit()
        except IntegrityError as exc:
            self._db.rollback()
            raise ConflictError(
                "An account with this email already exists.",
                error_code="DUPLICATE_EMAIL",
            ) from exc
        self._db.refresh(user)
        return user
