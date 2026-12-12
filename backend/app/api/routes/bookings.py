"""Booking API endpoints (`/api/bookings/*`)."""

from fastapi import APIRouter, Depends

from app.api.dependencies import get_current_user
from app.models.user import User

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.get("/me")
def list_my_bookings(
    _current_user: User = Depends(get_current_user),
) -> list[dict[str, object]]:
    """Return bookings owned by the authenticated user (stubbed for auth guard TDD)."""
    return []
