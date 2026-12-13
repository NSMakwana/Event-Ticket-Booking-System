"""Database engine, session factory, declarative base, and SQLite PRAGMA setup.

Aligns with specs/01-domain-and-rules.md:
- Supports SQLite (with foreign key enforcement enabled per connection) and PostgreSQL.
- Exposes `Base` for ORM models and `get_db` for request-scoped session management.
"""

from collections.abc import Generator
from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Base declarative class inherited by all SQLAlchemy ORM models."""


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection: Any, _connection_record: Any) -> None:
    """Enable foreign keys and lock busy timeout on every SQLite connection."""
    module_name = getattr(type(dbapi_connection), "__module__", "")
    if module_name.startswith("sqlite3"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=30000")
        cursor.close()


def normalize_database_url(database_url: str) -> str:
    """Trim whitespace and normalize legacy `postgres://` URLs to `postgresql://`."""
    normalized = database_url.strip()
    if normalized.lower().startswith("postgres://"):
        return f"postgresql://{normalized[len('postgres://'):]}"
    return normalized


def create_engine_for_url(database_url: str) -> Engine:
    """Create a SQLAlchemy Engine configured for SQLite or PostgreSQL."""
    normalized_url = normalize_database_url(database_url)
    is_sqlite = normalized_url.lower().startswith("sqlite")
    connect_args: dict[str, Any] = (
        {"check_same_thread": False, "timeout": 30.0} if is_sqlite else {}
    )
    return create_engine(
        normalized_url,
        connect_args=connect_args,
        pool_pre_ping=not is_sqlite,
    )


_settings = get_settings()
engine: Engine = create_engine_for_url(_settings.DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Yield a request-scoped SQLAlchemy session and ensure closure."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(target_engine: Engine | None = None) -> None:
    """Create registered database tables on the configured engine."""
    Base.metadata.create_all(bind=target_engine or engine)
