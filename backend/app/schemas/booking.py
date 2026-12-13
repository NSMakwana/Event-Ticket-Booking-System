"""Booking request and response DTO schemas."""

from pydantic import BaseModel, ConfigDict

from app.models.types import BookingStatus
from app.schemas.auth import UserSummary
from app.schemas.common import DecimalPriceOut, PosStrictInt, UTCDateTimeStr
from app.schemas.event import EventSummary


class BookingCreateRequest(BaseModel):
    """Request schema for `POST /api/events/:id/book` matching specs/02-api.md."""

    model_config = ConfigDict(extra="forbid")

    tickets: PosStrictInt


class BookingResponse(BaseModel):
    """Public booking representation matching specs/02-api.md."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    event_id: int
    tickets: int
    unit_price: DecimalPriceOut
    total_price: DecimalPriceOut
    booked_at: UTCDateTimeStr
    status: BookingStatus
    cancelled_at: UTCDateTimeStr | None = None
    user: UserSummary
    event: EventSummary
