/**
 * Bookings API service helpers bound to FastAPI `/api/bookings/*` endpoints.
 */

import { apiRequest } from "./client.js";

/**
 * Fetch bookings owned by the currently authenticated user (`GET /api/bookings/me`).
 */
export function fetchMyBookings({ signal } = {}) {
  return apiRequest("/bookings/me", { signal });
}

/**
 * Cancel a confirmed booking owned by the caller (`POST /api/bookings/:id/cancel`).
 */
export function cancelBooking(bookingId) {
  return apiRequest(`/bookings/${bookingId}/cancel`, {
    method: "POST",
  });
}
