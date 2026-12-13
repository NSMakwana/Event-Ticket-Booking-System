import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { AppRoutes } from "../App.jsx";
import { setStoredAuth } from "../api/client.js";
import { AuthProvider } from "../context/AuthContext.jsx";

function renderAt(initialRoute = "/") {
  return render(
    <MemoryRouter
      initialEntries={[initialRoute]}
      future={{ v7_startTransition: true, v7_relativeSplatPath: true }}
    >
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </MemoryRouter>
  );
}

function jsonResponse(status, body) {
  return Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    headers: {
      get: (name) =>
        name.toLowerCase() === "content-type" ? "application/json" : null,
    },
    json: () => Promise.resolve(body),
  });
}

function makeEvent(overrides = {}) {
  return {
    id: 1,
    event_code: "EVT-2027-001",
    name: "Winter Jazz Gala",
    venue: "Symphony Hall",
    category: "concert",
    date_time: new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString(),
    ticket_price: 75.5,
    seats_available: 3,
    created_at: "2026-12-12T08:00:00Z",
    updated_at: "2026-12-12T08:00:00Z",
    ...overrides,
  };
}

function makeBooking(overrides = {}) {
  const eventOverrides = overrides.event || {};
  const event = makeEvent({
    id: 1,
    event_code: "EVT-2027-001",
    name: "Winter Jazz Gala",
    venue: "Symphony Hall",
    category: "concert",
    ticket_price: 75.5,
    ...eventOverrides,
  });

  return {
    id: 10,
    user_id: 2,
    event_id: event.id,
    tickets: 2,
    unit_price: 75.5,
    total_price: 151.0,
    booked_at: "2027-01-05T10:30:00Z",
    status: "confirmed",
    cancelled_at: null,
    user: {
      id: 2,
      email: "alice@example.com",
      full_name: "Alice Smith",
    },
    ...overrides,
    event,
  };
}

describe("Ticket Booking Flow & My Bookings Page (TDD)", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
    window.localStorage.clear();
  });

  describe("Ticket Booking Flow (/ + BookModal)", () => {
    it("redirects unauthenticated users to /login when clicking Login to Book", async () => {
      const user = userEvent.setup();
      vi.stubGlobal("fetch", vi.fn(() => jsonResponse(200, [makeEvent()])));

      renderAt("/");

      expect(await screen.findByText("Winter Jazz Gala")).toBeInTheDocument();
      await user.click(screen.getByRole("link", { name: /login to book/i }));

      expect(
        await screen.findByRole("heading", { name: /sign in/i })
      ).toBeInTheDocument();
    });

    it("opens booking modal, updates live total, submits POST /api/events/{id}/book, closes modal, and updates remaining seats", async () => {
      const user = userEvent.setup();
      setStoredAuth({
        accessToken: "jwt-user-token",
        user: {
          id: 2,
          email: "alice@example.com",
          full_name: "Alice Smith",
          role: "user",
        },
      });

      const event = makeEvent({
        id: 1,
        name: "Winter Jazz Gala",
        ticket_price: 75.5,
        seats_available: 3,
      });

      const fetchMock = vi.fn((url, init = {}) => {
        if (String(url).endsWith("/api/events/1/book") && init.method === "POST") {
          return jsonResponse(201, {
            id: 101,
            user_id: 2,
            event_id: 1,
            tickets: 3,
            unit_price: 75.5,
            total_price: 226.5,
            booked_at: "2027-01-10T10:00:00Z",
            status: "confirmed",
            cancelled_at: null,
            user: {
              id: 2,
              email: "alice@example.com",
              full_name: "Alice Smith",
            },
            event,
          });
        }
        return jsonResponse(200, [event]);
      });
      vi.stubGlobal("fetch", fetchMock);

      renderAt("/");

      expect(await screen.findByText("Winter Jazz Gala")).toBeInTheDocument();
      await user.click(screen.getByRole("button", { name: /^book$/i }));

      const dialog = await screen.findByRole("dialog");
      expect(within(dialog).getByText(/winter jazz gala/i)).toBeInTheDocument();
      expect(within(dialog).getAllByText(/\$75\.50/).length).toBeGreaterThanOrEqual(1);
      expect(
        within(dialog).getByText(/3\s*seats?\s*available|available seats:\s*3/i)
      ).toBeInTheDocument();

      const qtyInput = within(dialog).getByLabelText(/tickets|quantity/i);
      expect(qtyInput).toHaveAttribute("min", "1");
      expect(qtyInput).toHaveAttribute("max", "3");

      await user.clear(qtyInput);
      await user.type(qtyInput, "3");

      expect(within(dialog).getByText(/\$226\.50/)).toBeInTheDocument();

      await user.click(
        within(dialog).getByRole("button", { name: /confirm booking/i })
      );

      await waitFor(() => {
        expect(fetchMock).toHaveBeenCalledWith(
          expect.stringMatching(/\/api\/events\/1\/book$/),
          expect.objectContaining({
            method: "POST",
            headers: expect.objectContaining({
              Authorization: "Bearer jwt-user-token",
            }),
          })
        );
      });

      const bookCall = fetchMock.mock.calls.find(([url]) =>
        String(url).endsWith("/api/events/1/book")
      );
      expect(JSON.parse(bookCall[1].body)).toEqual({ tickets: 3 });

      await waitFor(() => {
        expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
      });

      expect(screen.getByText(/booked 3 ticket/i)).toBeInTheDocument();
      expect(screen.getByText(/sold out/i)).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /^book$/i })).toBeDisabled();
    });

    it("renders an inline error alert inside the booking modal when backend rejects with 409 INSUFFICIENT_SEATS", async () => {
      const user = userEvent.setup();
      setStoredAuth({
        accessToken: "jwt-user-token",
        user: {
          id: 2,
          email: "alice@example.com",
          full_name: "Alice Smith",
          role: "user",
        },
      });

      const event = makeEvent({ id: 5, seats_available: 4 });
      const fetchMock = vi.fn((url, init = {}) => {
        if (String(url).endsWith("/api/events/5/book") && init.method === "POST") {
          return jsonResponse(409, {
            detail: "Not enough seats available for this booking.",
            error_code: "INSUFFICIENT_SEATS",
          });
        }
        return jsonResponse(200, [event]);
      });
      vi.stubGlobal("fetch", fetchMock);

      renderAt("/");

      expect(await screen.findByText("Winter Jazz Gala")).toBeInTheDocument();
      await user.click(screen.getByRole("button", { name: /^book$/i }));

      const dialog = await screen.findByRole("dialog");
      await user.click(
        within(dialog).getByRole("button", { name: /confirm booking/i })
      );

      const alert = await within(dialog).findByRole("alert");
      expect(alert).toHaveTextContent(
        /not enough seats available for this booking\./i
      );
      expect(screen.getByRole("dialog")).toBeInTheDocument();
    });
  });

  describe("MyBookingsPage (/my-bookings)", () => {
    beforeEach(() => {
      setStoredAuth({
        accessToken: "jwt-user-token",
        user: {
          id: 2,
          email: "alice@example.com",
          full_name: "Alice Smith",
          role: "user",
        },
      });
    });

    it("fetches GET /api/bookings/me and renders booking details with conditional Cancel buttons", async () => {
      const futureIso = new Date(Date.now() + 5 * 86_400_000).toISOString();
      const pastIso = new Date(Date.now() - 2 * 86_400_000).toISOString();

      const upcomingConfirmed = makeBooking({
        id: 10,
        tickets: 2,
        total_price: 151.0,
        booked_at: "2027-01-05T10:30:00Z",
        status: "confirmed",
        event: {
          id: 1,
          name: "Winter Jazz Gala",
          venue: "Symphony Hall",
          date_time: futureIso,
        },
      });
      const pastConfirmed = makeBooking({
        id: 11,
        tickets: 1,
        unit_price: 40.0,
        total_price: 40.0,
        booked_at: "2026-12-01T14:00:00Z",
        status: "confirmed",
        event: {
          id: 2,
          event_code: "EVT-PAST-2",
          name: "Past Tech Summit",
          venue: "Old Expo Center",
          date_time: pastIso,
          ticket_price: 40.0,
        },
      });
      const alreadyCancelled = makeBooking({
        id: 12,
        tickets: 3,
        unit_price: 20.0,
        total_price: 60.0,
        booked_at: "2027-01-06T09:00:00Z",
        status: "cancelled",
        cancelled_at: "2027-01-06T12:00:00Z",
        event: {
          id: 3,
          event_code: "EVT-CAN-3",
          name: "Cancelled Indie Show",
          venue: "Studio B",
          date_time: futureIso,
          ticket_price: 20.0,
        },
      });

      const fetchMock = vi.fn(() =>
        jsonResponse(200, [upcomingConfirmed, pastConfirmed, alreadyCancelled])
      );
      vi.stubGlobal("fetch", fetchMock);

      renderAt("/my-bookings");

      await waitFor(() => {
        expect(fetchMock).toHaveBeenCalledWith(
          expect.stringMatching(/\/api\/bookings\/me$/),
          expect.objectContaining({
            headers: expect.objectContaining({
              Authorization: "Bearer jwt-user-token",
            }),
          })
        );
      });

      expect(await screen.findByText("Winter Jazz Gala")).toBeInTheDocument();
      expect(screen.getByText(/symphony hall/i)).toBeInTheDocument();
      expect(screen.getByText(/2 tickets/i)).toBeInTheDocument();
      expect(screen.getByText(/\$151\.00/)).toBeInTheDocument();

      expect(screen.getByText("Past Tech Summit")).toBeInTheDocument();
      expect(screen.getByText(/old expo center/i)).toBeInTheDocument();
      expect(screen.getByText(/\$40\.00/)).toBeInTheDocument();

      expect(screen.getByText("Cancelled Indie Show")).toBeInTheDocument();
      expect(screen.getByText(/studio b/i)).toBeInTheDocument();
      expect(screen.getByText(/\$60\.00/)).toBeInTheDocument();

      expect(screen.getAllByText(/^confirmed$/i)).toHaveLength(2);
      expect(screen.getAllByText(/^cancelled$/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText(/2027|2026/).length).toBeGreaterThanOrEqual(3);

      // Only the upcoming confirmed booking should render an active Cancel button.
      const activeCancelButtons = screen
        .getAllByRole("button", { name: /^cancel$/i })
        .filter((btn) => !btn.disabled);
      expect(activeCancelButtons).toHaveLength(1);
    });

    it("displays an empty-state message with link back to / when user has no bookings", async () => {
      vi.stubGlobal("fetch", vi.fn(() => jsonResponse(200, [])));

      renderAt("/my-bookings");

      expect(
        await screen.findByText(/haven't booked any tickets yet|no bookings/i)
      ).toBeInTheDocument();
      expect(
        screen.getByRole("link", { name: /explore.*events|browse events/i })
      ).toHaveAttribute("href", "/");
    });

    it("cancels a confirmed upcoming booking via POST /api/bookings/{id}/cancel and updates status badge", async () => {
      const user = userEvent.setup();
      const futureIso = new Date(Date.now() + 5 * 86_400_000).toISOString();
      const confirmedBooking = makeBooking({
        id: 10,
        status: "confirmed",
        event: { date_time: futureIso },
      });
      const cancelledBooking = {
        ...confirmedBooking,
        status: "cancelled",
        cancelled_at: "2027-01-10T09:15:00Z",
      };

      const fetchMock = vi.fn((url, init = {}) => {
        if (
          String(url).endsWith("/api/bookings/10/cancel") &&
          init.method === "POST"
        ) {
          return jsonResponse(200, cancelledBooking);
        }
        return jsonResponse(200, [confirmedBooking]);
      });
      vi.stubGlobal("fetch", fetchMock);

      renderAt("/my-bookings");

      const cancelBtn = await screen.findByRole("button", { name: /^cancel$/i });
      expect(cancelBtn).toBeEnabled();

      await user.click(cancelBtn);

      await waitFor(() => {
        expect(fetchMock).toHaveBeenCalledWith(
          expect.stringMatching(/\/api\/bookings\/10\/cancel$/),
          expect.objectContaining({
            method: "POST",
            headers: expect.objectContaining({
              Authorization: "Bearer jwt-user-token",
            }),
          })
        );
      });

      expect(await screen.findByText(/^cancelled$/i)).toBeInTheDocument();
      const remainingCancel = screen.queryByRole("button", { name: /^cancel$/i });
      if (remainingCancel) {
        expect(remainingCancel).toBeDisabled();
      }
    });
  });
});
