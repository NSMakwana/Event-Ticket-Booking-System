"""Event request and response DTO schemas."""

from decimal import Decimal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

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


class EventSearchParams(BaseModel):
    """Query parameter schema for `GET /api/events/search` matching specs/02-api.md."""

    name: str | None = None
    venue: str | None = None
    category: EventCategory | None = None
    start_date: AwareDatetime | None = None
    end_date: AwareDatetime | None = None
    min_price: Decimal | None = Field(default=None, ge=Decimal("0"))
    max_price: Decimal | None = Field(default=None, ge=Decimal("0"))

    @model_validator(mode="after")
    def validate_ranges(self) -> "EventSearchParams":
        """Reject inverted date and price search bounds."""
        if (
            self.start_date is not None
            and self.end_date is not None
            and self.start_date > self.end_date
        ):
            raise ValueError("start_date must be less than or equal to end_date.")
        if (
            self.min_price is not None
            and self.max_price is not None
            and self.min_price > self.max_price
        ):
            raise ValueError("min_price must be less than or equal to max_price.")
        return self


class EventSummary(BaseModel):
    """Minimal event representation nested in booking responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    event_code: str
    name: str
    venue: str
    category: EventCategory
    date_time: UTCDateTimeStr
    ticket_price: DecimalPriceOut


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
