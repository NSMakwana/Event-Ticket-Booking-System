"""Booking routes placeholder (`/api/bookings/*`).

TODO (TDD): Implement `GET /api/bookings/me` and `POST /api/bookings/{id}/cancel`
per specs/02-api.md.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/bookings", tags=["bookings"])
