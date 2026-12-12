"""Booking API endpoints (`/api/bookings/*`)."""

from fastapi import APIRouter, Depends, status

from app.api.dependencies import PositiveId, get_current_user
from app.models.user import User

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.get("/me")
def list_my_bookings(
    _current_user: User = Depends(get_current_user),
) -> list[dict[str, object]]:
    """Return bookings owned by the authenticated user (stubbed for auth guard TDD)."""
    return []


@router.post("/{booking_id}/cancel", status_code=status.HTTP_200_OK)
def cancel_booking(
    booking_id: PositiveId,
    _current_user: User = Depends(get_current_user),
) -> dict[str, object]:
    """Cancel a booking owned by the caller (logic pending TDD)."""
    return {"id": booking_id}
