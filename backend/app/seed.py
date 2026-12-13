"""Idempotent admin user seeding helper for startup and CLI execution."""

from collections.abc import Callable
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal, init_db
from app.core.exceptions import ConflictError
from app.core.security import hash_password
from app.models.types import UserRole
from app.models.user import User
from app.repositories.user_repository import SQLAlchemyUserRepository


def _utc_now() -> datetime:
    """Return current timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


def seed_admin(
    db: Session,
    *,
    email: str | None = None,
    password: str | None = None,
    full_name: str | None = None,
    clock: Callable[[], datetime] = _utc_now,
) -> User | None:
    """Idempotently seed an initial admin user if credentials are configured and unused."""
    settings = get_settings()
    raw_email = settings.ADMIN_EMAIL if email is None else email
    raw_password = settings.ADMIN_PASSWORD if password is None else password
    raw_name = settings.ADMIN_FULL_NAME if full_name is None else full_name

    normalized_email = raw_email.strip().lower()
    if not normalized_email or not raw_password.strip():
        return None

    user_repo = SQLAlchemyUserRepository(db)
    if user_repo.get_by_email(normalized_email) is not None:
        return None

    normalized_name = raw_name.strip() or "System Admin"
    try:
        return user_repo.create(
            email=normalized_email,
            full_name=normalized_name,
            hashed_password=hash_password(raw_password),
            role=UserRole.ADMIN,
            created_at=clock(),
        )
    except ConflictError:
        return None


if __name__ == "__main__":
    init_db()
    with SessionLocal() as session:
        created = seed_admin(session)
        if created is not None:
            print(f"Seeded admin user: {created.email}")
        else:
            print("Admin seeding skipped (already exists or credentials unset).")
