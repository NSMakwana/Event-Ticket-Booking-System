"""FastAPI dependency injection factories."""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.repositories.user_repository import SQLAlchemyUserRepository
from app.services.auth_service import AuthService


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    """Construct an `AuthService` bound to the request database session."""
    return AuthService(user_repo=SQLAlchemyUserRepository(db))
