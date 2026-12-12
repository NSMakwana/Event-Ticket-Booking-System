"""Event request and response DTO schemas."""

from decimal import Decimal
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, ConfigDict, PlainSerializer

from app.models.types import EventCategory
from app.schemas.common import TrimmedStr, UTCDateTimeStr

DecimalPriceOut = Annotated[
    Decimal,
    PlainSerializer(lambda v: float(round(v, 2)), return_type=float),
]


class EventCreateRequest(BaseModel):
    """Request schema for `POST /api/events` (incremental TDD)."""

    event_code: TrimmedStr
    name: TrimmedStr
    venue: TrimmedStr
    category: EventCategory
    date_time: AwareDatetime
    ticket_price: Decimal
    seats_available: int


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
