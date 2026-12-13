import { Pencil, Plus, PlusCircle, Trash2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { deleteEvent, fetchUpcomingEvents } from "../api/events.js";
import AdminEventModal, { AddSeatsModal } from "../components/AdminEventModal.jsx";
import { formatDateTime, formatTicketPrice } from "../utils/formatters.js";

function sortEventsAsc(list) {
  return [...list].sort((a, b) => {
    const timeDiff = new Date(a.date_time).getTime() - new Date(b.date_time).getTime();
    return timeDiff !== 0 ? timeDiff : a.id - b.id;
  });
}

/**
 * Admin Event Management console (`/admin`) supporting event creation,
 * updates, atomic seat additions, and protected deletion.
 */
export default function AdminEventsPage() {
  const [events, setEvents] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState("");
  const [noticeMessage, setNoticeMessage] = useState("");
  const [eventModalState, setEventModalState] = useState({
    open: false,
    event: null,
  });
  const [seatsTargetEvent, setSeatsTargetEvent] = useState(null);
  const [deletingId, setDeletingId] = useState(null);

  const loadEvents = useCallback(async (signal) => {
    setIsLoading(true);
    setErrorMessage("");
    try {
      const data = await fetchUpcomingEvents({ signal });
      if (!signal?.aborted) {
        setEvents(Array.isArray(data) ? data : []);
      }
    } catch (err) {
      if (!signal?.aborted) {
        setErrorMessage(err?.message || "Unable to load events.");
      }
    } finally {
      if (!signal?.aborted) {
        setIsLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    loadEvents(controller.signal);
    return () => controller.abort();
  }, [loadEvents]);

  function handleSaved(savedEvent, wasEdit) {
    setEvents((prev) =>
      sortEventsAsc(
        wasEdit
          ? prev.map((item) => (item.id === savedEvent.id ? savedEvent : item))
          : [...prev, savedEvent]
      )
    );
    setEventModalState({ open: false, event: null });
    setErrorMessage("");
    setNoticeMessage(wasEdit ? "Event updated." : "Event created.");
  }

  function handleSeatsAdded(updatedEvent, addedCount) {
    setEvents((prev) =>
      prev.map((item) => (item.id === updatedEvent.id ? updatedEvent : item))
    );
    setSeatsTargetEvent(null);
    setErrorMessage("");
    setNoticeMessage(`Added ${addedCount} seats.`);
  }

  async function handleDelete(eventId) {
    setErrorMessage("");
    setNoticeMessage("");
    setDeletingId(eventId);
    try {
      await deleteEvent(eventId);
      setEvents((prev) => prev.filter((item) => item.id !== eventId));
      setNoticeMessage("Event deleted.");
    } catch (err) {
      setErrorMessage(err?.message || "Unable to delete event.");
    } finally {
      setDeletingId(null);
    }
  }

  return (
    <section className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900">
            Admin Event Management
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Create upcoming events, edit pricing or schedules, and add seat inventory.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setEventModalState({ open: true, event: null })}
          className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700"
        >
          <Plus className="h-4 w-4" aria-hidden="true" />
          <span>Create Event</span>
        </button>
      </div>

      {noticeMessage && (
        <div
          role="status"
          className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800"
        >
          {noticeMessage}
        </div>
      )}

      {errorMessage && (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
        >
          <span>{errorMessage}</span>
          <button
            type="button"
            onClick={() => loadEvents()}
            className="rounded-md border border-red-300 bg-white px-3 py-1 text-xs font-semibold text-red-700 hover:bg-red-100"
          >
            Retry
          </button>
        </div>
      )}

      {isLoading ? (
        <div aria-label="Loading events" className="space-y-3">
          {[1, 2, 3].map((item) => (
            <div
              key={item}
              className="h-16 animate-pulse rounded-xl border border-slate-200 bg-white"
            />
          ))}
        </div>
      ) : events.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
          <p className="text-base font-medium text-slate-700">
            No upcoming events found.
          </p>
        </div>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-600">
              <tr>
                <th className="px-4 py-3">Code</th>
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Venue</th>
                <th className="px-4 py-3">Category</th>
                <th className="px-4 py-3">Date &amp; Time</th>
                <th className="px-4 py-3">Price</th>
                <th className="px-4 py-3">Seats</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {events.map((event) => (
                <tr key={event.id} className="hover:bg-slate-50">
                  <td className="whitespace-nowrap px-4 py-3 font-mono text-xs text-slate-700">
                    {event.event_code}
                  </td>
                  <td className="px-4 py-3 font-medium text-slate-900">
                    {event.name}
                  </td>
                  <td className="px-4 py-3 text-slate-600">{event.venue}</td>
                  <td className="whitespace-nowrap px-4 py-3 capitalize text-slate-600">
                    {event.category}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-slate-600">
                    {formatDateTime(event.date_time)}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 font-medium text-slate-900">
                    {formatTicketPrice(event.ticket_price)}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-slate-700">
                    {event.seats_available}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-right">
                    <div className="inline-flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() =>
                          setEventModalState({ open: true, event })
                        }
                        className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
                      >
                        <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
                        <span>Edit</span>
                      </button>

                      <button
                        type="button"
                        onClick={() => setSeatsTargetEvent(event)}
                        className="inline-flex items-center gap-1 rounded-md border border-indigo-200 bg-indigo-50 px-2.5 py-1 text-xs font-medium text-indigo-700 hover:bg-indigo-100"
                      >
                        <PlusCircle className="h-3.5 w-3.5" aria-hidden="true" />
                        <span>Add Seats</span>
                      </button>

                      <button
                        type="button"
                        disabled={deletingId === event.id}
                        onClick={() => handleDelete(event.id)}
                        className="inline-flex items-center gap-1 rounded-md border border-red-200 bg-red-50 px-2.5 py-1 text-xs font-medium text-red-700 hover:bg-red-100 disabled:cursor-not-allowed disabled:opacity-60"
                      >
                        <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                        <span>Delete</span>
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {eventModalState.open && (
        <AdminEventModal
          event={eventModalState.event}
          onClose={() => setEventModalState({ open: false, event: null })}
          onSaved={handleSaved}
        />
      )}

      {seatsTargetEvent && (
        <AddSeatsModal
          event={seatsTargetEvent}
          onClose={() => setSeatsTargetEvent(null)}
          onAdded={handleSeatsAdded}
        />
      )}
    </section>
  );
}
