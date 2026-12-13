/**
 * Events API service helpers bound to FastAPI `/api/events/*` endpoints.
 */

import { toUtcIsoString } from "../utils/formatters.js";
import { apiRequest } from "./client.js";

function serializeEventPayload(payload) {
  return {
    event_code: payload.event_code.trim(),
    name: payload.name.trim(),
    venue: payload.venue.trim(),
    category: payload.category,
    date_time: toUtcIsoString(payload.date_time),
    ticket_price: Number(payload.ticket_price),
    seats_available: Number(payload.seats_available),
  };
}

/**
 * Fetch upcoming events (`GET /api/events`).
 */
export function fetchUpcomingEvents({ signal } = {}) {
  return apiRequest("/events", { signal });
}

/**
 * Search events with optional multi-filter criteria (`GET /api/events/search`),
 * omitting empty values and falling back to `/events` if no filters are active.
 */
export function searchEvents(filters = {}, { signal } = {}) {
  const params = new URLSearchParams();

  const trimmedName = filters.name?.trim();
  const trimmedVenue = filters.venue?.trim();

  if (trimmedName) {
    params.set("name", trimmedName);
  }
  if (trimmedVenue) {
    params.set("venue", trimmedVenue);
  }
  if (filters.category) {
    params.set("category", filters.category);
  }

  const startIso = toUtcIsoString(filters.start_date);
  if (startIso) {
    params.set("start_date", startIso);
  }

  const endIso = toUtcIsoString(filters.end_date);
  if (endIso) {
    params.set("end_date", endIso);
  }

  if (
    filters.min_price !== undefined &&
    filters.min_price !== null &&
    String(filters.min_price).trim() !== ""
  ) {
    params.set("min_price", String(filters.min_price).trim());
  }

  if (
    filters.max_price !== undefined &&
    filters.max_price !== null &&
    String(filters.max_price).trim() !== ""
  ) {
    params.set("max_price", String(filters.max_price).trim());
  }

  const query = params.toString();
  return apiRequest(query ? `/events/search?${query}` : "/events", { signal });
}

/**
 * Book whole-number tickets for an upcoming event (`POST /api/events/:id/book`).
 */
export function bookEvent(eventId, { tickets }) {
  return apiRequest(`/events/${eventId}/book`, {
    method: "POST",
    body: { tickets },
  });
}

/**
 * Create a new event (`POST /api/events`, Admin only).
 */
export function createEvent(payload) {
  return apiRequest("/events", {
    method: "POST",
    body: serializeEventPayload(payload),
  });
}

/**
 * Update an existing upcoming event (`PUT /api/events/:id`, Admin only).
 */
export function updateEvent(eventId, payload) {
  return apiRequest(`/events/${eventId}`, {
    method: "PUT",
    body: serializeEventPayload(payload),
  });
}

/**
 * Atomically add seats to an upcoming event (`POST /api/events/:id/add-seats`, Admin only).
 */
export function addSeats(eventId, { seats }) {
  return apiRequest(`/events/${eventId}/add-seats`, {
    method: "POST",
    body: { seats: Number(seats) },
  });
}

/**
 * Delete an event with no bookings (`DELETE /api/events/:id`, Admin only).
 */
export function deleteEvent(eventId) {
  return apiRequest(`/events/${eventId}`, {
    method: "DELETE",
  });
}
