"""Root `/api` router aggregator.

TODO (TDD): Include `auth`, `events`, and `bookings` routers once implemented.
Important: Register `GET /api/events/search` before `/api/events/{event_id}`
routes per specs/02-api.md Section 1.1.
"""

from fastapi import APIRouter

from app.api.routes import auth, bookings, events

api_router = APIRouter(prefix="/api")
api_router.include_router(auth.router)
api_router.include_router(events.router)
api_router.include_router(bookings.router)
