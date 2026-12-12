"""Event API endpoints (`/api/events/*`)."""

from fastapi import APIRouter, Depends, status

from app.api.dependencies import PositiveId, get_current_user, require_admin
from app.models.user import User
from app.schemas.event import EventCreateRequest

router = APIRouter(prefix="/events", tags=["events"])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_event(
    _payload: EventCreateRequest,
    _admin: User = Depends(require_admin),
) -> dict[str, object]:
    """Create a new event (Admin Only; body/logic pending TDD)."""
    return {}


@router.get("/search", status_code=status.HTTP_200_OK)
def search_events() -> list[dict[str, object]]:
    """Search events (Public; filters and query logic pending TDD)."""
    return []


@router.put("/{event_id}", status_code=status.HTTP_200_OK)
def update_event(
    event_id: PositiveId,
    _admin: User = Depends(require_admin),
) -> dict[str, object]:
    """Update an event (Admin Only; body/logic pending TDD)."""
    return {"id": event_id}


@router.delete("/{event_id}", status_code=status.HTTP_200_OK)
def delete_event(
    event_id: PositiveId,
    _admin: User = Depends(require_admin),
) -> dict[str, object]:
    """Delete an event (Admin Only; logic pending TDD)."""
    return {"id": event_id}


@router.post("/{event_id}/add-seats", status_code=status.HTTP_200_OK)
def add_seats(
    event_id: PositiveId,
    _admin: User = Depends(require_admin),
) -> dict[str, object]:
    """Add seats to an event (Admin Only; body/logic pending TDD)."""
    return {"id": event_id}


@router.post("/{event_id}/book", status_code=status.HTTP_201_CREATED)
def book_event(
    event_id: PositiveId,
    _current_user: User = Depends(get_current_user),
) -> dict[str, object]:
    """Book tickets for an event (Authenticated User; body/logic pending TDD)."""
    return {"event_id": event_id}
