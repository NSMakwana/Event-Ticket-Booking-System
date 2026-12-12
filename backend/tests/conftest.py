"""Shared pytest fixtures for backend integration and unit tests.

Provides an isolated per-test SQLite database (with `PRAGMA foreign_keys=ON`),
FastAPI `get_db` dependency override, and a `TestClient` instance without
touching production or local development `.db` files.
"""

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

import app.main as main_module
from app.core.database import Base, create_engine_for_url, get_db
from app.main import app
from app.core.security import create_access_token, hash_password
from app.models.types import UserRole
from app.models.user import User


@pytest.fixture()
def db_session(tmp_path: Path) -> Generator[Session, None, None]:
    """Create a fresh SQLite test database and yield an isolated session."""
    db_file = tmp_path / "test_event_booking.db"
    test_engine = create_engine_for_url(f"sqlite:///{db_file}")
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    Base.metadata.create_all(bind=test_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()


@pytest.fixture()
def client(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> Generator[TestClient, None, None]:
    """Yield a FastAPI TestClient wired to the isolated test database session."""

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    monkeypatch.setattr(main_module, "init_db", lambda: None)
    app.dependency_overrides[get_db] = _override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()

@pytest.fixture()
def standard_user(db_session: Session) -> User:
    """Persist and return a standard user account for authenticated test requests."""
    user = User(
        email="user@example.com",
        full_name="Standard User",
        hashed_password=hash_password("StrongPass123!"),
        role=UserRole.USER,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def admin_user(db_session: Session) -> User:
    """Persist and return an admin user account for RBAC test requests."""
    admin = User(
        email="admin@example.com",
        full_name="Admin User",
        hashed_password=hash_password("AdminPass123!"),
        role=UserRole.ADMIN,
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)
    return admin


@pytest.fixture()
def user_auth_headers(standard_user: User) -> dict[str, str]:
    """Return Bearer Authorization headers for `standard_user`."""
    token = create_access_token(
        user_id=standard_user.id,
        email=standard_user.email,
        role=standard_user.role.value,
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_auth_headers(admin_user: User) -> dict[str, str]:
    """Return Bearer Authorization headers for `admin_user`."""
    token = create_access_token(
        user_id=admin_user.id,
        email=admin_user.email,
        role=admin_user.role.value,
    )
    return {"Authorization": f"Bearer {token}"}