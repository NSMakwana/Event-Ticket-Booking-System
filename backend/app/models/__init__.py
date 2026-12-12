"""ORM models package.

Imports ORM models so `Base.metadata` discovers all tables for `init_db()`.
"""

from app.models.event import Event
from app.models.user import User

__all__ = ["Event", "User"]
