import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { AppRoutes } from "../App.jsx";
import { setStoredAuth } from "../api/client.js";
import { AuthProvider } from "../context/AuthContext.jsx";

function renderAt(initialRoute = "/admin") {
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
    date_time: "2027-12-25T19:00:00Z",
    ticket_price: 75.5,
    seats_available: 200,
    created_at: "2026-12-12T08:00:00Z",
    updated_at: "2026-12-12T08:00:00Z",
    ...overrides,
  };
}

function loginAsAdmin() {
  setStoredAuth({
    accessToken: "jwt-admin-token",
    user: {
      id: 1,
      email: "admin@example.com",
      full_name: "Admin User",
      role: "admin",
    },
  });
}

describe("AdminEventsPage (/admin) (TDD)", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
    window.localStorage.clear();
  });

  describe("Access & Event List", () => {
    it("redirects non-admin authenticated users from /admin to /", async () => {
      setStoredAuth({
        accessToken: "jwt-user-token",
        user: {
          id: 2,
          email: "user@example.com",
          full_name: "Standard User",
          role: "user",
        },
      });
      vi.stubGlobal("fetch", vi.fn(() => jsonResponse(200, [])));

      renderAt("/admin");

      expect(
        await screen.findByRole("heading", { name: /event ticket booking system/i })
      ).toBeInTheDocument();
      expect(screen.getByText(/admin access required/i)).toBeInTheDocument();
    });

    it("loads GET /api/events on mount and renders event columns plus Edit, Add Seats, and Delete actions", async () => {
      loginAsAdmin();
      const event = makeEvent();
      const fetchMock = vi.fn(() => jsonResponse(200, [event]));
      vi.stubGlobal("fetch", fetchMock);

      renderAt("/admin");

      await waitFor(() => {
        expect(fetchMock).toHaveBeenCalledWith(
          expect.stringMatching(/\/api\/events$/),
          expect.any(Object)
        );
      });

      expect(await screen.findByText("EVT-2027-001")).toBeInTheDocument();
      expect(screen.getByText("Winter Jazz Gala")).toBeInTheDocument();
      expect(screen.getByText("Symphony Hall")).toBeInTheDocument();
      expect(screen.getByText(/^concert$/i)).toBeInTheDocument();
      expect(screen.getByText(/₹75\.50/)).toBeInTheDocument();
      expect(screen.getByText(/\b200\b/)).toBeInTheDocument();
      expect(screen.getByText(/\bdec\b.*2027/i)).toBeInTheDocument();

      expect(screen.getByRole("button", { name: /^edit$/i })).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /^add seats$/i })).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /^delete$/i })).toBeInTheDocument();
    });
  });

  describe("Create Event (POST /api/events)", () => {
    beforeEach(() => {
      loginAsAdmin();
    });

    it("submits POST /api/events with UTC ISO date_time and numeric price/seats, adding created event to list", async () => {
      const user = userEvent.setup();
      const createdEvent = makeEvent({
        id: 2,
        event_code: "EVT-CONF-2027",
        name: "Global Tech Summit",
        venue: "Convention Center",
        category: "conference",
        date_time: "2027-06-15T09:00:00Z",
        ticket_price: 120.5,
        seats_available: 300,
      });

      const fetchMock = vi.fn((url, init = {}) => {
        if (String(url).endsWith("/api/events") && init.method === "POST") {
          return jsonResponse(201, createdEvent);
        }
        return jsonResponse(200, []);
      });
      vi.stubGlobal("fetch", fetchMock);

      renderAt("/admin");

      await user.click(
        await screen.findByRole("button", { name: /create event/i })
      );

      const dialog = await screen.findByRole("dialog");
      await user.type(within(dialog).getByLabelText(/event code/i), "EVT-CONF-2027");
      await user.type(within(dialog).getByLabelText(/event name/i), "Global Tech Summit");
      await user.type(within(dialog).getByLabelText(/venue/i), "Convention Center");
      await user.selectOptions(within(dialog).getByLabelText(/category/i), "conference");
      await user.type(within(dialog).getByLabelText(/date.*time/i), "2027-06-15T14:30");
      await user.type(within(dialog).getByLabelText(/ticket price/i), "120.50");
      await user.type(within(dialog).getByLabelText(/seats available/i), "300");

      await user.click(
        within(dialog).getByRole("button", { name: /create event|save/i })
      );

      await waitFor(() => {
        expect(fetchMock).toHaveBeenCalledWith(
          expect.stringMatching(/\/api\/events$/),
          expect.objectContaining({
            method: "POST",
            headers: expect.objectContaining({
              Authorization: "Bearer jwt-admin-token",
            }),
          })
        );
      });

      const postCall = fetchMock.mock.calls.find(
        ([url, init]) => String(url).endsWith("/api/events") && init?.method === "POST"
      );
      const sentBody = JSON.parse(postCall[1].body);
      expect(sentBody.event_code).toBe("EVT-CONF-2027");
      expect(sentBody.name).toBe("Global Tech Summit");
      expect(sentBody.venue).toBe("Convention Center");
      expect(sentBody.category).toBe("conference");
      expect(sentBody.date_time).toMatch(/Z$/);
      expect(sentBody.ticket_price).toBe(120.5);
      expect(sentBody.seats_available).toBe(300);

      await waitFor(() => {
        expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
      });
      expect(screen.getByText("Global Tech Summit")).toBeInTheDocument();
      expect(screen.getByText("EVT-CONF-2027")).toBeInTheDocument();
    });

    it("renders inline error alert inside modal on 409 DUPLICATE_EVENT_CODE", async () => {
      const user = userEvent.setup();
      const fetchMock = vi.fn((url, init = {}) => {
        if (String(url).endsWith("/api/events") && init.method === "POST") {
          return jsonResponse(409, {
            detail: "An event with this event_code already exists.",
            error_code: "DUPLICATE_EVENT_CODE",
          });
        }
        return jsonResponse(200, []);
      });
      vi.stubGlobal("fetch", fetchMock);

      renderAt("/admin");

      await user.click(
        await screen.findByRole("button", { name: /create event/i })
      );
      const dialog = await screen.findByRole("dialog");
      await user.type(within(dialog).getByLabelText(/event code/i), "EVT-DUP");
      await user.type(within(dialog).getByLabelText(/event name/i), "Duplicate Event");
      await user.type(within(dialog).getByLabelText(/venue/i), "Main Hall");
      await user.type(within(dialog).getByLabelText(/date.*time/i), "2027-06-15T14:30");
      await user.type(within(dialog).getByLabelText(/ticket price/i), "50");
      await user.type(within(dialog).getByLabelText(/seats available/i), "100");
      await user.click(
        within(dialog).getByRole("button", { name: /create event|save/i })
      );

      const alert = await within(dialog).findByRole("alert");
      expect(alert).toHaveTextContent(/already exists/i);
      expect(screen.getByRole("dialog")).toBeInTheDocument();
    });
  });

  describe("Update Event (PUT /api/events/{id})", () => {
    beforeEach(() => {
      loginAsAdmin();
    });

    it("pre-populates selected event values, submits PUT /api/events/{id}, and updates displayed list", async () => {
      const user = userEvent.setup();
      const original = makeEvent({
        id: 7,
        event_code: "EVT-EDIT-7",
        name: "Original Jazz Night",
        venue: "Old Hall",
        category: "concert",
        ticket_price: 50,
        seats_available: 100,
      });
      const updated = {
        ...original,
        name: "Updated Symphony Night",
        ticket_price: 85,
      };

      const fetchMock = vi.fn((url, init = {}) => {
        if (String(url).endsWith("/api/events/7") && init.method === "PUT") {
          return jsonResponse(200, updated);
        }
        return jsonResponse(200, [original]);
      });
      vi.stubGlobal("fetch", fetchMock);

      renderAt("/admin");

      expect(await screen.findByText("Original Jazz Night")).toBeInTheDocument();
      await user.click(screen.getByRole("button", { name: /^edit$/i }));

      const dialog = await screen.findByRole("dialog");
      const codeInput = within(dialog).getByLabelText(/event code/i);
      const nameInput = within(dialog).getByLabelText(/event name/i);
      const venueInput = within(dialog).getByLabelText(/venue/i);
      const dateInput = within(dialog).getByLabelText(/date.*time/i);
      const priceInput = within(dialog).getByLabelText(/ticket price/i);

      expect(codeInput).toHaveValue("EVT-EDIT-7");
      expect(nameInput).toHaveValue("Original Jazz Night");
      expect(venueInput).toHaveValue("Old Hall");
      expect(dateInput.value).toMatch(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/);

      await user.clear(nameInput);
      await user.type(nameInput, "Updated Symphony Night");
      await user.clear(priceInput);
      await user.type(priceInput, "85");

      await user.click(
        within(dialog).getByRole("button", { name: /save changes|update event/i })
      );

      await waitFor(() => {
        expect(fetchMock).toHaveBeenCalledWith(
          expect.stringMatching(/\/api\/events\/7$/),
          expect.objectContaining({
            method: "PUT",
            headers: expect.objectContaining({
              Authorization: "Bearer jwt-admin-token",
            }),
          })
        );
      });

      const putCall = fetchMock.mock.calls.find(
        ([url, init]) => String(url).endsWith("/api/events/7") && init?.method === "PUT"
      );
      const putBody = JSON.parse(putCall[1].body);
      expect(putBody.name).toBe("Updated Symphony Night");
      expect(putBody.ticket_price).toBe(85);
      expect(putBody.date_time).toMatch(/Z$/);

      await waitFor(() => {
        expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
      });
      expect(screen.getByText("Updated Symphony Night")).toBeInTheDocument();
      expect(screen.queryByText("Original Jazz Night")).not.toBeInTheDocument();
    });

    it("surfaces inline error alert on PUT /api/events/{id} 400 EVENT_IN_PAST rejection", async () => {
      const user = userEvent.setup();
      const event = makeEvent({ id: 7 });
      const fetchMock = vi.fn((url, init = {}) => {
        if (String(url).endsWith("/api/events/7") && init.method === "PUT") {
          return jsonResponse(400, {
            detail: "Past events cannot be modified and date_time must be in the future.",
            error_code: "EVENT_IN_PAST",
          });
        }
        return jsonResponse(200, [event]);
      });
      vi.stubGlobal("fetch", fetchMock);

      renderAt("/admin");

      expect(await screen.findByText("Winter Jazz Gala")).toBeInTheDocument();
      await user.click(screen.getByRole("button", { name: /^edit$/i }));

      const dialog = await screen.findByRole("dialog");
      await user.click(
        within(dialog).getByRole("button", { name: /save changes|update event/i })
      );

      const alert = await within(dialog).findByRole("alert");
      expect(alert).toHaveTextContent(/past events cannot be modified/i);
      expect(screen.getByRole("dialog")).toBeInTheDocument();
    });
  });

  describe("Add Seats (POST /api/events/{id}/add-seats)", () => {
    beforeEach(() => {
      loginAsAdmin();
    });

    it("submits positive integer seats to POST /api/events/{id}/add-seats and updates seats_available", async () => {
      const user = userEvent.setup();
      const event = makeEvent({ id: 3, seats_available: 200 });
      const updatedEvent = { ...event, seats_available: 250 };

      const fetchMock = vi.fn((url, init = {}) => {
        if (
          String(url).endsWith("/api/events/3/add-seats") &&
          init.method === "POST"
        ) {
          return jsonResponse(200, updatedEvent);
        }
        return jsonResponse(200, [event]);
      });
      vi.stubGlobal("fetch", fetchMock);

      renderAt("/admin");

      expect(await screen.findByText("Winter Jazz Gala")).toBeInTheDocument();
      await user.click(screen.getByRole("button", { name: /^add seats$/i }));

      const dialog = await screen.findByRole("dialog");
      const seatsInput = within(dialog).getByLabelText(/seats/i);
      await user.clear(seatsInput);
      await user.type(seatsInput, "50");

      await user.click(
        within(dialog).getByRole("button", { name: /confirm add seats|add seats/i })
      );

      await waitFor(() => {
        expect(fetchMock).toHaveBeenCalledWith(
          expect.stringMatching(/\/api\/events\/3\/add-seats$/),
          expect.objectContaining({ method: "POST" })
        );
      });

      const seatsCall = fetchMock.mock.calls.find(([url]) =>
        String(url).endsWith("/api/events/3/add-seats")
      );
      expect(JSON.parse(seatsCall[1].body)).toEqual({ seats: 50 });

      await waitFor(() => {
        expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
      });
      expect(screen.getByText(/\b250\b/)).toBeInTheDocument();
    });

    it("displays inline error alert when add-seats fails with 400 EVENT_IN_PAST", async () => {
      const user = userEvent.setup();
      const event = makeEvent({ id: 3, seats_available: 200 });
      const fetchMock = vi.fn((url, init = {}) => {
        if (
          String(url).endsWith("/api/events/3/add-seats") &&
          init.method === "POST"
        ) {
          return jsonResponse(400, {
            detail: "Cannot add seats to an event that has already started or passed.",
            error_code: "EVENT_IN_PAST",
          });
        }
        return jsonResponse(200, [event]);
      });
      vi.stubGlobal("fetch", fetchMock);

      renderAt("/admin");

      expect(await screen.findByText("Winter Jazz Gala")).toBeInTheDocument();
      await user.click(screen.getByRole("button", { name: /^add seats$/i }));

      const dialog = await screen.findByRole("dialog");
      const seatsInput = within(dialog).getByLabelText(/seats/i);
      await user.clear(seatsInput);
      await user.type(seatsInput, "10");
      await user.click(
        within(dialog).getByRole("button", { name: /confirm add seats|add seats/i })
      );

      const alert = await within(dialog).findByRole("alert");
      expect(alert).toHaveTextContent(/already started or passed/i);
    });
  });

  describe("Delete Event (DELETE /api/events/{id})", () => {
    beforeEach(() => {
      loginAsAdmin();
    });

    it("calls DELETE /api/events/{id} and removes event from list on 200 OK", async () => {
      const user = userEvent.setup();
      const event = makeEvent({ id: 9, name: "Removable Event" });
      const fetchMock = vi.fn((url, init = {}) => {
        if (String(url).endsWith("/api/events/9") && init.method === "DELETE") {
          return jsonResponse(200, {
            message: "Event deleted successfully",
            id: 9,
          });
        }
        return jsonResponse(200, [event]);
      });
      vi.stubGlobal("fetch", fetchMock);

      renderAt("/admin");

      expect(await screen.findByText("Removable Event")).toBeInTheDocument();
      await user.click(screen.getByRole("button", { name: /^delete$/i }));

      await waitFor(() => {
        expect(fetchMock).toHaveBeenCalledWith(
          expect.stringMatching(/\/api\/events\/9$/),
          expect.objectContaining({
            method: "DELETE",
            headers: expect.objectContaining({
              Authorization: "Bearer jwt-admin-token",
            }),
          })
        );
      });

      await waitFor(() => {
        expect(screen.queryByText("Removable Event")).not.toBeInTheDocument();
      });
    });

    it("displays inline error alert without removing event when backend returns 409 EVENT_HAS_BOOKINGS", async () => {
      const user = userEvent.setup();
      const event = makeEvent({ id: 9, name: "Booked Event" });
      const fetchMock = vi.fn((url, init = {}) => {
        if (String(url).endsWith("/api/events/9") && init.method === "DELETE") {
          return jsonResponse(409, {
            detail: "Cannot delete an event that has existing bookings.",
            error_code: "EVENT_HAS_BOOKINGS",
          });
        }
        return jsonResponse(200, [event]);
      });
      vi.stubGlobal("fetch", fetchMock);

      renderAt("/admin");

      expect(await screen.findByText("Booked Event")).toBeInTheDocument();
      await user.click(screen.getByRole("button", { name: /^delete$/i }));

      const alert = await screen.findByRole("alert");
      expect(alert).toHaveTextContent(
        /cannot delete an event that has existing bookings\./i
      );
      expect(screen.getByText("Booked Event")).toBeInTheDocument();
    });
  });
});
