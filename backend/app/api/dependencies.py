"""FastAPI dependency injection factories and authentication guards."""

from typing import Annotated, NoReturn

from fastapi import Depends, Path
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.models.types import UserRole
from app.models.user import User
from app.repositories.booking_repository import SQLAlchemyBookingRepository
from app.repositories.event_repository import SQLAlchemyEventRepository
from app.repositories.user_repository import SQLAlchemyUserRepository
from app.services.auth_service import AuthService
from app.services.booking_service import BookingService
from app.services.event_service import EventService

PositiveId = Annotated[int, Path(ge=1)]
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


def get_event_service(db: Session = Depends(get_db)) -> EventService:
    """Construct an `EventService` bound to the request database session."""
    return EventService(
        event_repo=SQLAlchemyEventRepository(db),
        booking_repo=SQLAlchemyBookingRepository(db),
    )


def get_booking_service(db: Session = Depends(get_db)) -> BookingService:
    """Construct a `BookingService` bound to the request database session."""
    return BookingService(
        event_repo=SQLAlchemyEventRepository(db),
        booking_repo=SQLAlchemyBookingRepository(db),
    )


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


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Verify the authenticated user has the `admin` role."""
    if current_user.role != UserRole.ADMIN:
        raise ForbiddenError(
            "Admin privileges are required for this action.",
            error_code="ADMIN_REQUIRED",
        )
    return current_user
