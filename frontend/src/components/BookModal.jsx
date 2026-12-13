import { X } from "lucide-react";
import { useState } from "react";

import { bookEvent } from "../api/events.js";
import { formatCurrency, formatTicketPrice } from "../utils/formatters.js";

/**
 * Modal dialog allowing authenticated users to choose whole-number ticket count
 * and confirm a booking (`POST /api/events/:id/book`).
 */
export default function BookModal({ event, onClose, onBooked, onRefreshNeeded }) {
  const [ticketsInput, setTicketsInput] = useState("1");
  const [errorMessage, setErrorMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  if (!event) {
    return null;
  }

  const trimmed = ticketsInput.trim();
  const parsedTickets = /^\d+$/.test(trimmed) ? Number(trimmed) : NaN;
  const isValidTickets =
    Number.isInteger(parsedTickets) &&
    parsedTickets >= 1 &&
    parsedTickets <= event.seats_available;

  const totalPriceDisplay = isValidTickets
    ? formatCurrency(Number(event.ticket_price) * parsedTickets)
    : formatCurrency(0);

  async function handleSubmit(submitEvent) {
    submitEvent.preventDefault();
    if (!isValidTickets || isSubmitting) {
      return;
    }

    setErrorMessage("");
    setIsSubmitting(true);
    try {
      const createdBooking = await bookEvent(event.id, {
        tickets: parsedTickets,
      });
      onBooked(createdBooking);
    } catch (err) {
      setErrorMessage(err?.message || "Unable to complete booking.");
      if (
        err?.errorCode === "INSUFFICIENT_SEATS" ||
        err?.errorCode === "EVENT_IN_PAST"
      ) {
        onRefreshNeeded?.();
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="book-modal-title"
        className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-6 shadow-xl"
      >
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2
              id="book-modal-title"
              className="text-xl font-bold text-slate-900"
            >
              Book Tickets — {event.name}
            </h2>
            <p className="mt-1 text-sm text-slate-600">
              {event.seats_available} seats available &middot;{" "}
              {formatTicketPrice(event.ticket_price)} per ticket
            </p>
          </div>

          <button
            type="button"
            aria-label="Close modal"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>

        {errorMessage && (
          <div
            role="alert"
            className="mt-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
          >
            {errorMessage}
          </div>
        )}

        <form onSubmit={handleSubmit} noValidate className="mt-5 space-y-4">
          <div>
            <label
              htmlFor="booking-tickets-input"
              className="block text-sm font-medium text-slate-700"
            >
              Number of Tickets
            </label>
            <input
              id="booking-tickets-input"
              name="tickets"
              type="number"
              min={1}
              max={event.seats_available}
              step={1}
              value={ticketsInput}
              onChange={(e) => setTicketsInput(e.target.value)}
              className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
            />
            {!isValidTickets && (
              <p className="mt-1 text-xs text-red-600">
                Enter a whole number from 1 to {event.seats_available}.
              </p>
            )}
          </div>

          <div className="flex items-center justify-between rounded-lg bg-slate-50 px-4 py-3">
            <span className="text-sm font-medium text-slate-700">
              Total Price
            </span>
            <span className="text-lg font-bold text-slate-900">
              {totalPriceDisplay}
            </span>
          </div>

          <div className="flex items-center justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={!isValidTickets || isSubmitting}
              className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isSubmitting ? "Booking..." : "Confirm Booking"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
