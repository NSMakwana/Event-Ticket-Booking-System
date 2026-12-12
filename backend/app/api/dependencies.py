"""FastAPI dependency injection factories and authentication guards."""

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import UnauthorizedError
from app.core.security import decode_access_token
from app.models.user import User
from app.repositories.user_repository import SQLAlchemyUserRepository
from app.services.auth_service import AuthService

from typing import NoReturn

_bearer_scheme = HTTPBearer(auto_error=False)

def _raise_unauthorized() -> NoReturn:
    """Raise a standardized 401 Unauthorized domain exception."""
    raise UnauthorizedError(
        "Authentication credentials were not provided or are invalid.",
        error_code="UNAUTHORIZED",
    )

def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    """Construct an `AuthService` bound to the request database session."""
    return AuthService(user_repo=SQLAlchemyUserRepository(db))


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Validate Bearer JWT and return the authenticated `User`."""
    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
        or not credentials.credentials
    ):
        _raise_unauthorized()
        

    payload = decode_access_token(credentials.credentials)
    try:
        user_id = int(payload["sub"])
    except (TypeError, ValueError) :
        _raise_unauthorized()       

    user = SQLAlchemyUserRepository(db).get_by_id(user_id)
    if user is None:
        _raise_unauthorized()
            
    return user
