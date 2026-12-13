import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { AppRoutes } from "../App.jsx";
import { setStoredAuth } from "../api/client.js";
import { AuthProvider } from "../context/AuthContext.jsx";

function renderDashboard() {
  return render(
    <MemoryRouter
      initialEntries={["/"]}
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
    seats_available: 200,
    created_at: "2026-12-12T08:00:00Z",
    updated_at: "2026-12-12T08:00:00Z",
    ...overrides,
  };
}

describe("EventsDashboardPage (/) (TDD)", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
    window.localStorage.clear();
  });

  describe("Initial load & EventCard rendering", () => {
    it("fetches GET /api/events on mount and renders all event fields", async () => {
      const event = makeEvent({
        id: 1,
        event_code: "EVT-2027-001",
        name: "Winter Jazz Gala",
        venue: "Symphony Hall",
        category: "concert",
        ticket_price: 75.5,
        seats_available: 200,
      });
      const fetchMock = vi.fn(() => jsonResponse(200, [event]));
      vi.stubGlobal("fetch", fetchMock);

      renderDashboard();

      await waitFor(() => {
        expect(fetchMock).toHaveBeenCalledWith(
          expect.stringMatching(/\/api\/events$/),
          expect.any(Object)
        );
      });

      const eventTitle = await screen.findByText("Winter Jazz Gala");
      const eventCard = eventTitle.closest("article");
      expect(eventCard).not.toBeNull();
      expect(within(eventCard).getByText("EVT-2027-001")).toBeInTheDocument();
      expect(within(eventCard).getByText(/symphony hall/i)).toBeInTheDocument();
      expect(within(eventCard).getByText(/^concert$/i)).toBeInTheDocument();
      expect(within(eventCard).getByText(/₹75\.50/)).toBeInTheDocument();
      expect(within(eventCard).getByText(/200 seats available/i)).toBeInTheDocument();
      expect(
        within(eventCard).getByText(/\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\b/i)
      ).toBeInTheDocument();
    });

    it("renders clean empty state when no upcoming events exist", async () => {
      vi.stubGlobal("fetch", vi.fn(() => jsonResponse(200, [])));

      renderDashboard();

      expect(
        await screen.findByText(/no upcoming events available/i)
      ).toBeInTheDocument();
    });

    it("renders an inline error alert when loading events fails", async () => {
      vi.stubGlobal(
        "fetch",
        vi.fn(() =>
          jsonResponse(500, {
            detail: "Database connection failed.",
            error_code: "INTERNAL_ERROR",
          })
        )
      );

      renderDashboard();

      const alert = await screen.findByRole("alert");
      expect(alert).toHaveTextContent(/database connection failed|unable to load events/i);
    });
  });

  describe('"Book" button state rules', () => {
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

    it("renders an enabled Book button for an upcoming event with seats_available > 0", async () => {
      const upcomingEvent = makeEvent({
        id: 10,
        name: "Available Concert",
        seats_available: 15,
        date_time: new Date(Date.now() + 86_400_000).toISOString(),
      });
      vi.stubGlobal("fetch", vi.fn(() => jsonResponse(200, [upcomingEvent])));

      renderDashboard();

      expect(await screen.findByText("Available Concert")).toBeInTheDocument();
      const bookBtn = screen.getByRole("button", { name: /^book$/i });
      expect(bookBtn).toBeEnabled();
    });

    it("renders a disabled Book button when seats_available === 0 (sold out)", async () => {
      const soldOutEvent = makeEvent({
        id: 11,
        name: "Sold Out Show",
        seats_available: 0,
        date_time: new Date(Date.now() + 86_400_000).toISOString(),
      });
      vi.stubGlobal("fetch", vi.fn(() => jsonResponse(200, [soldOutEvent])));

      renderDashboard();

      expect(await screen.findByText("Sold Out Show")).toBeInTheDocument();
      expect(screen.getByText(/^sold out$/i)).toBeInTheDocument();
      const bookBtn = screen.getByRole("button", { name: /^book$/i });
      expect(bookBtn).toBeDisabled();
    });

    it("renders a disabled Book button when event date_time is in the past or started", async () => {
      const pastEvent = makeEvent({
        id: 12,
        name: "Ended Conference",
        seats_available: 50,
        date_time: new Date(Date.now() - 60_000).toISOString(),
      });
      vi.stubGlobal("fetch", vi.fn(() => jsonResponse(200, [pastEvent])));

      renderDashboard();

      expect(await screen.findByText("Ended Conference")).toBeInTheDocument();
      const bookBtn = screen.getByRole("button", { name: /^book$/i });
      expect(bookBtn).toBeDisabled();
    });
  });

  describe("Search & Multi-Filter controls", () => {
    it("queries GET /api/events/search with only non-empty params, renders results, and resets back to GET /api/events", async () => {
      const user = userEvent.setup();
      const initialEvent = makeEvent({
        id: 1,
        event_code: "EVT-INIT-01",
        name: "Opening Night Rock",
      });
      const filteredEvent = makeEvent({
        id: 2,
        event_code: "EVT-JAZZ-99",
        name: "Blue Note Jazz",
        venue: "Downtown Club",
        category: "concert",
        ticket_price: 45,
        seats_available: 30,
      });

      const fetchMock = vi.fn((url) => {
        if (String(url).includes("/api/events/search")) {
          return jsonResponse(200, [filteredEvent]);
        }
        return jsonResponse(200, [initialEvent]);
      });
      vi.stubGlobal("fetch", fetchMock);

      renderDashboard();

      expect(await screen.findByText("Opening Night Rock")).toBeInTheDocument();

      const nameInput = screen.getByLabelText(/event name/i);
      const venueInput = screen.getByLabelText(/venue/i);
      const categorySelect = screen.getByLabelText(/category/i);
      const startDateInput = screen.getByLabelText(/start date/i);
      const endDateInput = screen.getByLabelText(/end date/i);
      const minPriceInput = screen.getByLabelText(/min price/i);
      const maxPriceInput = screen.getByLabelText(/max price/i);

      await user.type(nameInput, "  Jazz  ");
      await user.selectOptions(categorySelect, "concert");
      await user.type(startDateInput, "2027-05-01T10:00");
      await user.type(minPriceInput, "20");
      await user.type(maxPriceInput, "100");
      // Keep venue and end_date empty to confirm empty params are omitted.

      await user.click(screen.getByRole("button", { name: /^search$/i }));

      await waitFor(() => {
        expect(fetchMock).toHaveBeenCalledWith(
          expect.stringContaining("/api/events/search"),
          expect.any(Object)
        );
      });

      const searchCall = fetchMock.mock.calls.find(([url]) =>
        String(url).includes("/api/events/search")
      );
      const parsedUrl = new URL(searchCall[0], "http://localhost");
      expect(parsedUrl.searchParams.get("name")).toBe("Jazz");
      expect(parsedUrl.searchParams.get("category")).toBe("concert");
      expect(parsedUrl.searchParams.get("min_price")).toBe("20");
      expect(parsedUrl.searchParams.get("max_price")).toBe("100");
      expect(parsedUrl.searchParams.get("start_date")).toMatch(/Z$/);
      expect(parsedUrl.searchParams.has("venue")).toBe(false);
      expect(parsedUrl.searchParams.has("end_date")).toBe(false);

      expect(await screen.findByText("Blue Note Jazz")).toBeInTheDocument();
      expect(screen.queryByText("Opening Night Rock")).not.toBeInTheDocument();

      await user.click(
        screen.getByRole("button", { name: /reset|clear/i })
      );

      expect(nameInput).toHaveValue("");
      expect(venueInput).toHaveValue("");
      expect(categorySelect).toHaveValue("");
      expect(startDateInput).toHaveValue("");
      expect(endDateInput).toHaveValue("");
      expect(minPriceInput).toHaveValue(null);
      expect(maxPriceInput).toHaveValue(null);

      await waitFor(() => {
        const eventListCalls = fetchMock.mock.calls.filter(([url]) =>
          /\/api\/events$/.test(String(url))
        );
        expect(eventListCalls.length).toBeGreaterThanOrEqual(2);
      });
      expect(await screen.findByText("Opening Night Rock")).toBeInTheDocument();
    });
  });
});
