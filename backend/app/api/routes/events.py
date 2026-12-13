"""Event API endpoints (`/api/events/*`)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.dependencies import (
    PositiveId,
    get_booking_service,
    get_current_user,
    get_event_service,
    require_admin,
)
from app.models.event import Event
from app.models.user import User
from app.schemas.booking import BookingCreateRequest, BookingResponse
from app.schemas.common import DeleteResponse
from app.schemas.event import (
    AddSeatsRequest,
    EventCreateRequest,
    EventResponse,
    EventSearchParams,
    EventUpdateRequest,
)
from app.services.booking_service import BookingService
from app.services.event_service import EventService

router = APIRouter(prefix="/events", tags=["events"])


def _to_event_response(event: Event) -> EventResponse:
    """Convert an event ORM model to the public event response schema."""
    return EventResponse.model_validate(event)


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventCreateRequest,
    _admin: User = Depends(require_admin),
    event_service: EventService = Depends(get_event_service),
) -> EventResponse:
    """Create a new event (Admin Only)."""
    event = event_service.create_event(
        event_code=payload.event_code,
        name=payload.name,
        venue=payload.venue,
        category=payload.category,
        date_time=payload.date_time,
        ticket_price=payload.ticket_price,
        seats_available=payload.seats_available,
    )
    return _to_event_response(event)


@router.get("", response_model=list[EventResponse], status_code=status.HTTP_200_OK)
def list_upcoming_events(
    event_service: EventService = Depends(get_event_service),
) -> list[EventResponse]:
    """List upcoming events only (Public)."""
    return [_to_event_response(event) for event in event_service.list_upcoming()]


@router.get("/search", response_model=list[EventResponse], status_code=status.HTTP_200_OK)
def search_events(
    filters: Annotated[EventSearchParams, Query()],
    event_service: EventService = Depends(get_event_service),
) -> list[EventResponse]:
    """Search events (Public), defaulting to upcoming unless dates are provided."""
    events = event_service.search_events(
        name=filters.name,
        venue=filters.venue,
        category=filters.category,
        start_date=filters.start_date,
        end_date=filters.end_date,
        min_price=filters.min_price,
        max_price=filters.max_price,
    )
    return [_to_event_response(event) for event in events]


@router.put("/{event_id}", response_model=EventResponse, status_code=status.HTTP_200_OK)
def update_event(
    event_id: PositiveId,
    payload: EventUpdateRequest,
    _admin: User = Depends(require_admin),
    event_service: EventService = Depends(get_event_service),
) -> EventResponse:
    """Update an event (Admin Only)."""
    updated = event_service.update_event(
        event_id=event_id,
        event_code=payload.event_code,
        name=payload.name,
        venue=payload.venue,
        category=payload.category,
        date_time=payload.date_time,
        ticket_price=payload.ticket_price,
        seats_available=payload.seats_available,
    )
    return _to_event_response(updated)


@router.delete("/{event_id}", response_model=DeleteResponse, status_code=status.HTTP_200_OK)
def delete_event(
    event_id: PositiveId,
    _admin: User = Depends(require_admin),
    event_service: EventService = Depends(get_event_service),
) -> DeleteResponse:
    """Delete an event if it has no bookings (Admin Only)."""
    event_service.delete_event(event_id=event_id)
    return DeleteResponse(message="Event deleted successfully", id=event_id)


@router.post(
    "/{event_id}/add-seats",
    response_model=EventResponse,
    status_code=status.HTTP_200_OK,
)
def add_seats(
    event_id: PositiveId,
    payload: AddSeatsRequest,
    _admin: User = Depends(require_admin),
    event_service: EventService = Depends(get_event_service),
) -> EventResponse:
    """Atomically add seats to an upcoming event (Admin Only)."""
    updated = event_service.add_seats(event_id=event_id, seats=payload.seats)
    return _to_event_response(updated)


@router.post(
    "/{event_id}/book",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED,
)
def book_event(
    event_id: PositiveId,
    payload: BookingCreateRequest,
    current_user: User = Depends(get_current_user),
    booking_service: BookingService = Depends(get_booking_service),
) -> BookingResponse:
    """Book tickets for an upcoming event (Authenticated User)."""
    booking = booking_service.book_tickets(
        user_id=current_user.id,
        event_id=event_id,
        tickets=payload.tickets,
    )
    return BookingResponse.model_validate(booking)
