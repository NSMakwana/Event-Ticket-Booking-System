"""Event request and response DTO schemas."""

from pydantic import AwareDatetime, BaseModel


class EventCreateRequest(BaseModel):
    """Minimal request schema for `POST /api/events` (incremental TDD)."""

    event_code: str
    name: str
    venue: str
    category: str
    date_time: AwareDatetime
    ticket_price: float
    seats_available: int
