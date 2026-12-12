"""Event routes placeholder (`/api/events/*`).

TODO (TDD): Implement `GET /api/events`, `GET /api/events/search` (before `/{id}`),
`POST /api/events`, `PUT /api/events/{id}`, `DELETE /api/events/{id}`,
`POST /api/events/{id}/book`, and `POST /api/events/{id}/add-seats` per specs/02-api.md.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/events", tags=["events"])
