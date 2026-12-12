"""Authentication API endpoints (`/api/auth/*`)."""

from fastapi import APIRouter, Depends, status

from app.api.dependencies import get_auth_service
from app.schemas.auth import RegisterRequest, UserResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    payload: RegisterRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> UserResponse:
    """Register a new standard user account."""
    user = auth_service.register(
        email=payload.email,
        full_name=payload.full_name,
        password=payload.password,
    )
    return UserResponse.model_validate(user)
