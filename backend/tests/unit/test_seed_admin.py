"""Unit tests for the idempotent `seed_admin` startup helper."""

from collections.abc import Generator

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.database import Base, create_engine_for_url
from app.core.security import verify_password
from app.models.types import UserRole
from app.models.user import User


@pytest.fixture()
def in_memory_db() -> Generator[Session, None, None]:
    """Provide an isolated in-memory SQLite session for `seed_admin` unit tests."""
    engine = create_engine_for_url("sqlite:///:memory:")
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture(autouse=True)
def _reset_settings_cache(
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[None, None, None]:
    """Isolate `seed_admin` tests from any local `.env` file and clear cached Settings."""
    import app.seed as seed_module
    from app.core.config import Settings

    get_settings.cache_clear()
    monkeypatch.setattr(seed_module, "get_settings", lambda: Settings(_env_file=None))
    yield
    get_settings.cache_clear()


def test_seed_admin_creates_normalized_admin_with_hashed_password(
    in_memory_db: Session, monkeypatch: pytest.MonkeyPatch
):
    """seed_admin creates a role='admin' user with normalized email and bcrypt password hash."""
    from app.seed import seed_admin

    monkeypatch.setenv("ADMIN_EMAIL", "  Admin.User@Example.COM  ")
    monkeypatch.setenv("ADMIN_PASSWORD", "SuperSecretAdmin123!")
    monkeypatch.setenv("ADMIN_FULL_NAME", "  Platform Admin  ")

    seed_admin(in_memory_db)

    users = list(in_memory_db.scalars(select(User)).all())
    assert len(users) == 1
    created = users[0]
    assert created.email == "admin.user@example.com"
    assert created.full_name == "Platform Admin"
    assert created.role == UserRole.ADMIN
    assert created.hashed_password != "SuperSecretAdmin123!"
    assert verify_password("SuperSecretAdmin123!", created.hashed_password) is True


def test_seed_admin_is_idempotent_and_does_not_overwrite_existing_user(
    in_memory_db: Session, monkeypatch: pytest.MonkeyPatch
):
    """Calling seed_admin twice (or with an existing email) does nothing and preserves password."""
    from app.seed import seed_admin

    monkeypatch.setenv("ADMIN_EMAIL", "admin@example.com")
    monkeypatch.setenv("ADMIN_PASSWORD", "OriginalAdminPass123!")
    seed_admin(in_memory_db)

    monkeypatch.setenv("ADMIN_EMAIL", "  ADMIN@EXAMPLE.COM  ")
    monkeypatch.setenv("ADMIN_PASSWORD", "NewAttemptedPassword999!")
    get_settings.cache_clear()

    seed_admin(in_memory_db)

    user_count = in_memory_db.scalar(select(func.count()).select_from(User))
    assert user_count == 1
    persisted = in_memory_db.scalar(
        select(User).where(User.email == "admin@example.com")
    )
    assert persisted is not None
    assert persisted.role == UserRole.ADMIN
    assert verify_password("OriginalAdminPass123!", persisted.hashed_password) is True
    assert verify_password("NewAttemptedPassword999!", persisted.hashed_password) is False


@pytest.mark.parametrize(
    ("admin_email", "admin_password"),
    [
        (None, None),
        ("", "StrongAdminPass123!"),
        ("   ", "StrongAdminPass123!"),
        ("admin@example.com", ""),
        ("admin@example.com", "   "),
    ],
    ids=[
        "unset_env",
        "empty_email",
        "whitespace_email",
        "empty_password",
        "whitespace_password",
    ],
)
def test_seed_admin_skips_cleanly_when_credentials_missing_or_empty(
    in_memory_db: Session,
    monkeypatch: pytest.MonkeyPatch,
    admin_email: str | None,
    admin_password: str | None,
):
    """seed_admin skips without raising or creating rows if ADMIN_EMAIL or ADMIN_PASSWORD is blank/unset."""
    from app.seed import seed_admin

    if admin_email is None:
        monkeypatch.delenv("ADMIN_EMAIL", raising=False)
    else:
        monkeypatch.setenv("ADMIN_EMAIL", admin_email)

    if admin_password is None:
        monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    else:
        monkeypatch.setenv("ADMIN_PASSWORD", admin_password)

    seed_admin(in_memory_db)

    user_count = in_memory_db.scalar(select(func.count()).select_from(User))
    assert user_count == 0
