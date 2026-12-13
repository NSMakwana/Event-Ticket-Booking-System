import { useCallback, useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";

import { fetchUpcomingEvents, searchEvents } from "../api/events.js";
import BookModal from "../components/BookModal.jsx";
import EventCard from "../components/EventCard.jsx";
import EventFilters from "../components/EventFilters.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { formatCurrency } from "../utils/formatters.js";

function hasAnyFilter(filters) {
  if (!filters) {
    return false;
  }
  return Boolean(
    filters.name?.trim() ||
      filters.venue?.trim() ||
      filters.category ||
      filters.start_date ||
      filters.end_date ||
      String(filters.min_price ?? "").trim() !== "" ||
      String(filters.max_price ?? "").trim() !== ""
  );
}

/**
 * Upcoming Events Dashboard (`/`) featuring search/multi-filter controls,
 * event cards, and booking modal flow.
 */
export default function EventsDashboardPage() {
  const { isAuthenticated } = useAuth();
  const location = useLocation();

  const [events, setEvents] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState("");
  const [activeFilters, setActiveFilters] = useState(null);
  const [selectedEvent, setSelectedEvent] = useState(null);
  const [bookingConfirmation, setBookingConfirmation] = useState("");

  const loadUpcoming = useCallback(async (signal) => {
    setIsLoading(true);
    setErrorMessage("");
    try {
      const data = await fetchUpcomingEvents({ signal });
      if (!signal?.aborted) {
        setEvents(Array.isArray(data) ? data : []);
      }
    } catch (err) {
      if (!signal?.aborted) {
        setErrorMessage(err?.message || "Unable to load events. Please try again.");
      }
    } finally {
      if (!signal?.aborted) {
        setIsLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    loadUpcoming(controller.signal);
    return () => controller.abort();
  }, [loadUpcoming]);

  async function handleSearch(filters) {
    const filtersApplied = hasAnyFilter(filters);
    setActiveFilters(filtersApplied ? filters : null);
    setIsLoading(true);
    setErrorMessage("");
    try {
      const data = filtersApplied
        ? await searchEvents(filters)
        : await fetchUpcomingEvents();
      setEvents(Array.isArray(data) ? data : []);
    } catch (err) {
      setErrorMessage(err?.message || "Unable to load events. Please try again.");
    } finally {
      setIsLoading(false);
    }
  }

  function handleReset() {
    setActiveFilters(null);
    loadUpcoming();
  }

  function handleRetry() {
    if (activeFilters) {
      handleSearch(activeFilters);
    } else {
      loadUpcoming();
    }
  }

  function handleBooked(booking) {
    setEvents((prev) =>
      prev.map((item) =>
        item.id === booking.event_id
          ? {
              ...item,
              seats_available: Math.max(0, item.seats_available - booking.tickets),
            }
          : item
      )
    );
    const eventTitle = booking.event?.name || "event";
    setBookingConfirmation(
      `Booked ${booking.tickets} ticket(s) for ${eventTitle}. Total: ${formatCurrency(
        booking.total_price
      )}.`
    );
    setSelectedEvent(null);
  }

  return (
    <section className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900">
          Event Ticket Booking System
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Browse upcoming events, filter by category or price, and reserve your seats.
        </p>
      </div>

      {location.state?.notice && (
        <div
          role="status"
          className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800"
        >
          {location.state.notice}
        </div>
      )}

      {bookingConfirmation && (
        <div
          role="status"
          className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800"
        >
          <span>{bookingConfirmation}</span>
          <Link
            to="/my-bookings"
            className="font-semibold text-emerald-900 underline hover:text-emerald-700"
          >
            View My Bookings
          </Link>
        </div>
      )}

      <EventFilters
        onSearch={handleSearch}
        onReset={handleReset}
        isSearching={isLoading}
      />

      {errorMessage && (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
        >
          <span>{errorMessage}</span>
          <button
            type="button"
            onClick={handleRetry}
            className="rounded-md border border-red-300 bg-white px-3 py-1 text-xs font-semibold text-red-700 hover:bg-red-100"
          >
            Retry
          </button>
        </div>
      )}

      {isLoading ? (
        <div
          aria-label="Loading events"
          className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3"
        >
          {[1, 2, 3].map((item) => (
            <div
              key={item}
              className="h-56 animate-pulse rounded-xl border border-slate-200 bg-white p-5"
            />
          ))}
        </div>
      ) : errorMessage ? null : events.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
          <p className="text-base font-medium text-slate-700">
            {activeFilters
              ? "No events match your search criteria."
              : "No upcoming events available."}
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
          {events.map((event) => (
            <EventCard
              key={event.id}
              event={event}
              isAuthenticated={isAuthenticated}
              onSelectBook={(chosen) => {
                setBookingConfirmation("");
                setSelectedEvent(chosen);
              }}
            />
          ))}
        </div>
      )}

      {selectedEvent && (
        <BookModal
          event={selectedEvent}
          onClose={() => setSelectedEvent(null)}
          onBooked={handleBooked}
          onRefreshNeeded={handleRetry}
        />
      )}
    </section>
  );
}
