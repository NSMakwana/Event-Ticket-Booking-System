import { CalendarClock, MapPin, Tag, Users } from "lucide-react";
import { Link } from "react-router-dom";

function formatEventDate(isoString) {
  const parsed = new Date(isoString);
  if (Number.isNaN(parsed.getTime())) {
    return isoString;
  }
  return parsed.toLocaleString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function formatTicketPrice(price) {
  const numeric = Number(price);
  if (!Number.isFinite(numeric) || numeric === 0) {
    return "Free";
  }
  return `$${numeric.toFixed(2)}`;
}

/**
 * Displays a single event card with spec-compliant price, seat status, and `"Book"` button state.
 */
export default function EventCard({ event, isAuthenticated }) {
  const isSoldOut = event.seats_available === 0;
  const isPastEvent = new Date(event.date_time) <= new Date();
  const isBookDisabled = isSoldOut || isPastEvent;

  return (
    <article className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-sm transition hover:shadow-md">
      <div>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="inline-flex items-center rounded-md bg-slate-100 px-2.5 py-0.5 font-mono text-xs font-medium text-slate-700">
            {event.event_code}
          </span>
          <span className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-medium capitalize text-indigo-700">
            <Tag className="h-3 w-3" aria-hidden="true" />
            {event.category}
          </span>
        </div>

        <h2 className="mt-3 text-lg font-semibold text-slate-900">
          {event.name}
        </h2>

        <dl className="mt-3 space-y-2 text-sm text-slate-600">
          <div className="flex items-center gap-2">
            <MapPin className="h-4 w-4 shrink-0 text-slate-400" aria-hidden="true" />
            <dt className="sr-only">Venue</dt>
            <dd>{event.venue}</dd>
          </div>

          <div className="flex items-center gap-2">
            <CalendarClock
              className="h-4 w-4 shrink-0 text-slate-400"
              aria-hidden="true"
            />
            <dt className="sr-only">Date and Time</dt>
            <dd>{formatEventDate(event.date_time)}</dd>
          </div>

          <div className="flex items-center gap-2">
            <Users className="h-4 w-4 shrink-0 text-slate-400" aria-hidden="true" />
            <dt className="sr-only">Seats</dt>
            <dd>
              {isSoldOut ? (
                <span className="font-semibold text-red-600">Sold Out</span>
              ) : (
                <span>{event.seats_available} seats available</span>
              )}
            </dd>
          </div>
        </dl>
      </div>

      <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-4">
        <div>
          <span className="block text-xs uppercase tracking-wide text-slate-500">
            Price
          </span>
          <span className="text-lg font-bold text-slate-900">
            {formatTicketPrice(event.ticket_price)}
          </span>
        </div>

        {isAuthenticated ? (
          <button
            type="button"
            disabled={isBookDisabled}
            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300 disabled:text-slate-600"
          >
            Book
          </button>
        ) : (
          <Link
            to="/login"
            state={{ from: "/" }}
            className="rounded-lg border border-indigo-200 bg-indigo-50 px-3.5 py-2 text-sm font-medium text-indigo-700 transition hover:bg-indigo-100"
          >
            Login to Book
          </Link>
        )}
      </div>
    </article>
  );
}
