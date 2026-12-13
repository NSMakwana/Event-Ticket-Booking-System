"""Booking API endpoints (`/api/bookings/*`)."""

from fastapi import APIRouter, Depends, status

from app.api.dependencies import PositiveId, get_booking_service, get_current_user
from app.models.user import User
from app.schemas.booking import BookingResponse
from app.services.booking_service import BookingService

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.get("/me", response_model=list[BookingResponse], status_code=status.HTTP_200_OK)
def list_my_bookings(
    current_user: User = Depends(get_current_user),
    booking_service: BookingService = Depends(get_booking_service),
) -> list[BookingResponse]:
    """Return bookings owned by the authenticated user newest first."""
    bookings = booking_service.list_my_bookings(user_id=current_user.id)
    return [BookingResponse.model_validate(booking) for booking in bookings]


@router.post("/{booking_id}/cancel", response_model=BookingResponse, status_code=status.HTTP_200_OK)
def cancel_booking(
    booking_id: PositiveId,
    current_user: User = Depends(get_current_user),
    booking_service: BookingService = Depends(get_booking_service),
) -> BookingResponse:
    """Cancel a booking owned by the caller."""
    booking = booking_service.cancel_booking(
        booking_id=booking_id,
        user_id=current_user.id,
    )
    return BookingResponse.model_validate(booking)
