/**
 * Events API service helpers bound to FastAPI `/api/events/*` endpoints.
 */

import { apiRequest } from "./client.js";

function toUtcIsoString(localDateTime) {
  if (!localDateTime) {
    return null;
  }
  const parsed = new Date(localDateTime);
  if (Number.isNaN(parsed.getTime())) {
    return null;
  }
  return parsed.toISOString();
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
