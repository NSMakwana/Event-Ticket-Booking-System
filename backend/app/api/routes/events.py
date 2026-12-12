"""Event API endpoints (`/api/events/*`)."""

from fastapi import APIRouter, Depends, status

from app.api.dependencies import require_admin
from app.models.user import User

router = APIRouter(prefix="/events", tags=["events"])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_event(
    _admin: User = Depends(require_admin),
) -> dict[str, object]:
    """Create a new event (Admin Only; body/logic pending TDD)."""
    return {}


@router.put("/{event_id}", status_code=status.HTTP_200_OK)
def update_event(
    event_id: int,
    _admin: User = Depends(require_admin),
) -> dict[str, object]:
    """Update an event (Admin Only; body/logic pending TDD)."""
    return {"id": event_id}


@router.delete("/{event_id}", status_code=status.HTTP_200_OK)
def delete_event(
    event_id: int,
    _admin: User = Depends(require_admin),
) -> dict[str, object]:
    """Delete an event (Admin Only; logic pending TDD)."""
    return {"id": event_id}


@router.post("/{event_id}/add-seats", status_code=status.HTTP_200_OK)
def add_seats(
    event_id: int,
    _admin: User = Depends(require_admin),
) -> dict[str, object]:
    """Add seats to an event (Admin Only; body/logic pending TDD)."""
    return {"id": event_id}
