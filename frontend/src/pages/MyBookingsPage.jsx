import { CalendarClock, MapPin, Ticket } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { cancelBooking, fetchMyBookings } from "../api/bookings.js";
import { formatCurrency, formatDateTime } from "../utils/formatters.js";

/**
 * Authenticated user's personal booking history (`/my-bookings`) with conditional cancellation.
 */
export default function MyBookingsPage() {
  const [bookings, setBookings] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState("");
  const [actionNotice, setActionNotice] = useState("");
  const [cancellingId, setCancellingId] = useState(null);

  const loadBookings = useCallback(async (signal) => {
    setIsLoading(true);
    setErrorMessage("");
    try {
      const data = await fetchMyBookings({ signal });
      if (!signal?.aborted) {
        setBookings(Array.isArray(data) ? data : []);
      }
    } catch (err) {
      if (!signal?.aborted) {
        setErrorMessage(err?.message || "Unable to load your bookings.");
      }
    } finally {
      if (!signal?.aborted) {
        setIsLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    loadBookings(controller.signal);
    return () => controller.abort();
  }, [loadBookings]);

  async function handleCancel(bookingId) {
    setErrorMessage("");
    setActionNotice("");
    setCancellingId(bookingId);
    try {
      const updated = await cancelBooking(bookingId);
      setBookings((prev) =>
        prev.map((item) => (item.id === bookingId ? updated : item))
      );
      setActionNotice("Booking cancelled successfully.");
    } catch (err) {
      setErrorMessage(err?.message || "Unable to cancel booking.");
      loadBookings();
    } finally {
      setCancellingId(null);
    }
  }

  return (
    <section className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900">
          My Bookings
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Review your confirmed reservations and cancel before events start.
        </p>
      </div>

      {actionNotice && (
        <div
          role="status"
          className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800"
        >
          {actionNotice}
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
            onClick={() => loadBookings()}
            className="rounded-md border border-red-300 bg-white px-3 py-1 text-xs font-semibold text-red-700 hover:bg-red-100"
          >
            Retry
          </button>
        </div>
      )}

      {isLoading ? (
        <div aria-label="Loading bookings" className="space-y-4">
          {[1, 2].map((item) => (
            <div
              key={item}
              className="h-32 animate-pulse rounded-xl border border-slate-200 bg-white p-5"
            />
          ))}
        </div>
      ) : errorMessage && bookings.length === 0 ? null : bookings.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
          <p className="text-base font-medium text-slate-700">
            You haven&apos;t booked any tickets yet.
          </p>
          <Link
            to="/"
            className="mt-4 inline-flex rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
          >
            Explore Upcoming Events
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {bookings.map((booking) => {
            const eventDate = booking.event?.date_time;
            const isUpcoming = eventDate ? new Date(eventDate) > new Date() : false;
            const canCancel = booking.status === "confirmed" && isUpcoming;
            const isCancelling = cancellingId === booking.id;

            return (
              <article
                key={booking.id}
                className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:flex-row sm:items-center"
              >
                <div className="space-y-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs text-slate-500">
                      #{booking.id}
                    </span>
                    <span
                      className={
                        booking.status === "confirmed"
                          ? "rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold capitalize text-emerald-800"
                          : "rounded-full bg-slate-200 px-2.5 py-0.5 text-xs font-semibold capitalize text-slate-700"
                      }
                    >
                      {booking.status}
                    </span>
                    {booking.event?.event_code && (
                      <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-xs text-slate-600">
                        {booking.event.event_code}
                      </span>
                    )}
                  </div>

                  <h2 className="text-lg font-semibold text-slate-900">
                    {booking.event?.name}
                  </h2>

                  <div className="flex flex-wrap gap-x-5 gap-y-1 text-sm text-slate-600">
                    <span className="inline-flex items-center gap-1.5">
                      <MapPin className="h-4 w-4 text-slate-400" aria-hidden="true" />
                      {booking.event?.venue}
                    </span>
                    <span className="inline-flex items-center gap-1.5">
                      <CalendarClock
                        className="h-4 w-4 text-slate-400"
                        aria-hidden="true"
                      />
                      {formatDateTime(booking.event?.date_time)}
                    </span>
                    <span className="inline-flex items-center gap-1.5">
                      <Ticket className="h-4 w-4 text-slate-400" aria-hidden="true" />
                      {booking.tickets}{" "}
                      {booking.tickets === 1 ? "ticket" : "tickets"}
                    </span>
                  </div>

                  <p className="text-xs text-slate-500">
                    Booked on {formatDateTime(booking.booked_at)}
                    {booking.status === "cancelled" && booking.cancelled_at
                      ? ` · Cancelled on ${formatDateTime(booking.cancelled_at)}`
                      : ""}
                  </p>
                </div>

                <div className="flex flex-col items-start gap-3 sm:items-end">
                  <div className="text-left sm:text-right">
                    <span className="block text-xs uppercase tracking-wide text-slate-500">
                      Total Paid
                    </span>
                    <span className="text-lg font-bold text-slate-900">
                      {formatCurrency(booking.total_price)}
                    </span>
                  </div>

                  {canCancel ? (
                    <button
                      type="button"
                      disabled={isCancelling}
                      onClick={() => handleCancel(booking.id)}
                      className="rounded-lg border border-red-300 bg-white px-4 py-2 text-sm font-medium text-red-700 transition hover:bg-red-50 disabled:cursor-not-allowed disabled:opacity-60"
                    >
                      {isCancelling ? "Cancelling..." : "Cancel"}
                    </button>
                  ) : booking.status === "confirmed" ? (
                    <span className="text-xs font-medium text-slate-500">
                      Event Started — Cancellation Closed
                    </span>
                  ) : null}
                </div>
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}
