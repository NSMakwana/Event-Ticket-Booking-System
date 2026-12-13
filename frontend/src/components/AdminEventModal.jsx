import { X } from "lucide-react";
import { useEffect, useState } from "react";

import { addSeats, createEvent, updateEvent } from "../api/events.js";
import { mapValidationErrors } from "../utils/formErrors.js";
import { toLocalDateTimeInputValue } from "../utils/formatters.js";

const CATEGORIES = ["concert", "conference", "sports", "theatre"];

function buildInitialEventForm(event) {
  if (!event) {
    return {
      event_code: "",
      name: "",
      venue: "",
      category: "concert",
      date_time: "",
      ticket_price: "",
      seats_available: "",
    };
  }
  return {
    event_code: event.event_code || "",
    name: event.name || "",
    venue: event.venue || "",
    category: event.category || "concert",
    date_time: toLocalDateTimeInputValue(event.date_time),
    ticket_price: String(event.ticket_price ?? ""),
    seats_available: String(event.seats_available ?? ""),
  };
}

function ModalShell({ titleId, title, subtitle, onClose, children }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className="w-full max-w-lg rounded-xl border border-slate-200 bg-white p-6 shadow-xl"
      >
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 id={titleId} className="text-xl font-bold text-slate-900">
              {title}
            </h2>
            {subtitle && (
              <p className="mt-1 text-sm text-slate-600">{subtitle}</p>
            )}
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

        {children}
      </div>
    </div>
  );
}

/**
 * Create / Edit Event modal (`POST /api/events` and `PUT /api/events/:id`).
 */
export default function AdminEventModal({ event, onClose, onSaved }) {
  const isEditing = Boolean(event);
  const [formValues, setFormValues] = useState(() =>
    buildInitialEventForm(event)
  );
  const [errorMessage, setErrorMessage] = useState("");
  const [fieldErrors, setFieldErrors] = useState({});
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    setFormValues(buildInitialEventForm(event));
    setErrorMessage("");
    setFieldErrors({});
  }, [event]);

  function updateField(field) {
    return (e) => {
      const { value } = e.target;
      setFormValues((prev) => ({ ...prev, [field]: value }));
    };
  }

  function validateForm() {
    const errors = {};
    if (!formValues.event_code.trim()) {
      errors.event_code = "Event code is required.";
    }
    if (!formValues.name.trim()) {
      errors.name = "Event name is required.";
    }
    if (!formValues.venue.trim()) {
      errors.venue = "Venue is required.";
    }
    if (!formValues.date_time || Number.isNaN(new Date(formValues.date_time).getTime())) {
      errors.date_time = "Valid date and time are required.";
    }
    const priceRaw = String(formValues.ticket_price).trim();
    const priceVal = priceRaw === "" ? NaN : Number(priceRaw);
    if (!Number.isFinite(priceVal) || priceVal < 0) {
      errors.ticket_price = "Ticket price must be 0 or greater.";
    }
    const seatsRaw = String(formValues.seats_available).trim();
    if (!/^\d+$/.test(seatsRaw)) {
      errors.seats_available = "Seats available must be a whole number >= 0.";
    }
    return errors;
  }

  async function handleSubmit(submitEvent) {
    submitEvent.preventDefault();
    setErrorMessage("");
    setFieldErrors({});

    const clientErrors = validateForm();
    if (Object.keys(clientErrors).length > 0) {
      setFieldErrors(clientErrors);
      setErrorMessage("Please fix the highlighted event fields.");
      return;
    }

    setIsSubmitting(true);
    try {
      const saved = isEditing
        ? await updateEvent(event.id, formValues)
        : await createEvent(formValues);
      onSaved(saved, isEditing);
    } catch (err) {
      setErrorMessage(err?.message || "Unable to save event.");
      setFieldErrors(mapValidationErrors(err));
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <ModalShell
      titleId="admin-event-modal-title"
      title={isEditing ? "Edit Event" : "Create Event"}
      subtitle={
        isEditing
          ? "Update upcoming event details."
          : "Schedule a new upcoming event."
      }
      onClose={onClose}
    >
      {errorMessage && (
        <div
          role="alert"
          className="mt-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
        >
          {errorMessage}
        </div>
      )}

      <form onSubmit={handleSubmit} noValidate className="mt-5 space-y-4">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label
              htmlFor="admin-event-code"
              className="block text-sm font-medium text-slate-700"
            >
              Event Code
            </label>
            <input
              id="admin-event-code"
              name="event_code"
              type="text"
              value={formValues.event_code}
              onChange={updateField("event_code")}
              placeholder="EVT-2027-001"
              className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
            />
            {fieldErrors.event_code && (
              <p className="mt-1 text-xs text-red-600">{fieldErrors.event_code}</p>
            )}
          </div>

          <div>
            <label
              htmlFor="admin-event-category"
              className="block text-sm font-medium text-slate-700"
            >
              Category
            </label>
            <select
              id="admin-event-category"
              name="category"
              value={formValues.category}
              onChange={updateField("category")}
              className="mt-1 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm capitalize text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
            >
              {CATEGORIES.map((category) => (
                <option key={category} value={category}>
                  {category}
                </option>
              ))}
            </select>
            {fieldErrors.category && (
              <p className="mt-1 text-xs text-red-600">{fieldErrors.category}</p>
            )}
          </div>
        </div>

        <div>
          <label
            htmlFor="admin-event-name"
            className="block text-sm font-medium text-slate-700"
          >
            Event Name
          </label>
          <input
            id="admin-event-name"
            name="name"
            type="text"
            value={formValues.name}
            onChange={updateField("name")}
            placeholder="Winter Jazz Gala"
            className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
          />
          {fieldErrors.name && (
            <p className="mt-1 text-xs text-red-600">{fieldErrors.name}</p>
          )}
        </div>

        <div>
          <label
            htmlFor="admin-event-venue"
            className="block text-sm font-medium text-slate-700"
          >
            Venue
          </label>
          <input
            id="admin-event-venue"
            name="venue"
            type="text"
            value={formValues.venue}
            onChange={updateField("venue")}
            placeholder="Symphony Hall"
            className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
          />
          {fieldErrors.venue && (
            <p className="mt-1 text-xs text-red-600">{fieldErrors.venue}</p>
          )}
        </div>

        <div>
          <label
            htmlFor="admin-event-datetime"
            className="block text-sm font-medium text-slate-700"
          >
            Date &amp; Time
          </label>
          <input
            id="admin-event-datetime"
            name="date_time"
            type="datetime-local"
            value={formValues.date_time}
            onChange={updateField("date_time")}
            className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
          />
          {fieldErrors.date_time && (
            <p className="mt-1 text-xs text-red-600">{fieldErrors.date_time}</p>
          )}
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label
              htmlFor="admin-event-price"
              className="block text-sm font-medium text-slate-700"
            >
              Ticket Price
            </label>
            <input
              id="admin-event-price"
              name="ticket_price"
              type="number"
              min="0"
              step="0.01"
              value={formValues.ticket_price}
              onChange={updateField("ticket_price")}
              placeholder="75.50"
              className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
            />
            {fieldErrors.ticket_price && (
              <p className="mt-1 text-xs text-red-600">{fieldErrors.ticket_price}</p>
            )}
          </div>

          <div>
            <label
              htmlFor="admin-event-seats"
              className="block text-sm font-medium text-slate-700"
            >
              Seats Available
            </label>
            <input
              id="admin-event-seats"
              name="seats_available"
              type="number"
              min="0"
              step="1"
              value={formValues.seats_available}
              onChange={updateField("seats_available")}
              placeholder="200"
              className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
            />
            {fieldErrors.seats_available && (
              <p className="mt-1 text-xs text-red-600">{fieldErrors.seats_available}</p>
            )}
          </div>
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
            disabled={isSubmitting}
            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isSubmitting
              ? "Saving..."
              : isEditing
                ? "Save Changes"
                : "Create Event"}
          </button>
        </div>
      </form>
    </ModalShell>
  );
}

/**
 * Compact modal to atomically add seats to an upcoming event (`POST /api/events/:id/add-seats`).
 */
export function AddSeatsModal({ event, onClose, onAdded }) {
  const [seatsInput, setSeatsInput] = useState("10");
  const [errorMessage, setErrorMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  if (!event) {
    return null;
  }

  const trimmed = seatsInput.trim();
  const parsedSeats = /^\d+$/.test(trimmed) ? Number(trimmed) : NaN;
  const isValidSeats = Number.isInteger(parsedSeats) && parsedSeats >= 1;

  async function handleSubmit(submitEvent) {
    submitEvent.preventDefault();
    if (!isValidSeats || isSubmitting) {
      return;
    }

    setErrorMessage("");
    setIsSubmitting(true);
    try {
      const updated = await addSeats(event.id, { seats: parsedSeats });
      onAdded(updated, parsedSeats);
    } catch (err) {
      setErrorMessage(err?.message || "Unable to add seats.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <ModalShell
      titleId="add-seats-modal-title"
      title={`Add Seats — ${event.name}`}
      subtitle={`Current seats available: ${event.seats_available}`}
      onClose={onClose}
    >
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
            htmlFor="admin-add-seats-input"
            className="block text-sm font-medium text-slate-700"
          >
            Seats to Add
          </label>
          <input
            id="admin-add-seats-input"
            name="seats"
            type="number"
            min={1}
            step={1}
            value={seatsInput}
            onChange={(e) => setSeatsInput(e.target.value)}
            className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
          />
          {!isValidSeats && (
            <p className="mt-1 text-xs text-red-600">
              Enter a whole number of at least 1.
            </p>
          )}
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
            disabled={!isValidSeats || isSubmitting}
            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isSubmitting ? "Adding..." : "Confirm Add Seats"}
          </button>
        </div>
      </form>
    </ModalShell>
  );
}
