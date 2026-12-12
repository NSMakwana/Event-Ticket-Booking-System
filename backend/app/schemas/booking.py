"""Booking request and response DTO schemas."""

from pydantic import BaseModel, ConfigDict

from app.schemas.common import PosStrictInt


class BookingCreateRequest(BaseModel):
    """Request schema for `POST /api/events/:id/book` matching specs/02-api.md."""

    model_config = ConfigDict(extra="forbid")

    tickets: PosStrictInt
