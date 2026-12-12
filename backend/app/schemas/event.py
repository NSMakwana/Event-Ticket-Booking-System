"""Event request and response DTO schemas."""

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from app.models.types import EventCategory
from app.schemas.common import (
    DecimalPriceOut,
    NonNegPrice,
    NonNegStrictInt,
    PosStrictInt,
    TrimmedStr,
    UTCDateTimeStr,
)


class EventCreateRequest(BaseModel):
    """Request schema for `POST /api/events` matching specs/02-api.md."""

    model_config = ConfigDict(extra="forbid")

    event_code: TrimmedStr = Field(min_length=1, max_length=50)
    name: TrimmedStr = Field(min_length=1, max_length=200)
    venue: TrimmedStr = Field(min_length=1, max_length=200)
    category: EventCategory
    date_time: AwareDatetime
    ticket_price: NonNegPrice
    seats_available: NonNegStrictInt


class EventUpdateRequest(EventCreateRequest):
    """Request schema for `PUT /api/events/:id` matching specs/02-api.md."""


class AddSeatsRequest(BaseModel):
    """Request schema for `POST /api/events/:id/add-seats` matching specs/02-api.md."""

    model_config = ConfigDict(extra="forbid")

    seats: PosStrictInt


class EventResponse(BaseModel):
    """Public event representation matching specs/02-api.md."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    event_code: str
    name: str
    venue: str
    category: EventCategory
    date_time: UTCDateTimeStr
    ticket_price: DecimalPriceOut
    seats_available: int
    created_at: UTCDateTimeStr
    updated_at: UTCDateTimeStr
