import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { AppRoutes } from "../App.jsx";
import { setStoredAuth } from "../api/client.js";
import { AuthProvider } from "../context/AuthContext.jsx";

function renderWithRoute(initialRoute = "/") {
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

describe("Auth pages & Navbar (TDD)", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
    window.localStorage.clear();
  });

  describe("RegisterPage (/register)", () => {
    it("renders full name, email, and password inputs, submits trimmed values, and redirects to /login on 201", async () => {
      const user = userEvent.setup();
      const fetchMock = vi.fn((url) => {
        if (String(url).includes("/auth/register")) {
          return jsonResponse(201, {
            id: 1,
            email: "alice.smith@example.com",
            full_name: "Alice Smith",
            role: "user",
            created_at: "2026-12-13T10:00:00Z",
          });
        }
        return jsonResponse(200, []);
      });
      vi.stubGlobal("fetch", fetchMock);

      renderWithRoute("/register");

      const fullNameInput = screen.getByLabelText(/full name/i);
      const emailInput = screen.getByLabelText(/email/i);
      const passwordInput = screen.getByLabelText(/password/i);
      const submitBtn = screen.getByRole("button", { name: /create account|register/i });

      expect(screen.queryByLabelText(/role/i)).not.toBeInTheDocument();

      await user.type(fullNameInput, "  Alice Smith  ");
      await user.type(emailInput, "  Alice.Smith@Example.COM  ");
      await user.type(passwordInput, "StrongPassword123!");
      await user.click(submitBtn);

      await waitFor(() => {
        expect(fetchMock).toHaveBeenCalledWith(
          expect.stringMatching(/\/api\/auth\/register$/),
          expect.objectContaining({
            method: "POST",
          })
        );
      });

      const [, requestInit] = fetchMock.mock.calls.find(([url]) =>
        String(url).includes("/auth/register")
      );
      const sentBody = JSON.parse(requestInit.body);
      expect(sentBody.full_name).toBe("Alice Smith");
      expect(sentBody.email).toBe(sentBody.email.trim());
      expect(sentBody.email.toLowerCase()).toBe("alice.smith@example.com");
      expect(sentBody.password).toBe("StrongPassword123!");
      expect(sentBody).not.toHaveProperty("role");

      expect(
        await screen.findByRole("heading", { name: /sign in/i })
      ).toBeInTheDocument();
      expect(
        screen.getByText(/account created successfully\. please sign in\./i)
      ).toBeInTheDocument();
    });

    it("renders inline error feedback when registration fails with 409 DUPLICATE_EMAIL", async () => {
      const user = userEvent.setup();
      const fetchMock = vi.fn(() =>
        jsonResponse(409, {
          detail: "An account with this email already exists.",
          error_code: "DUPLICATE_EMAIL",
        })
      );
      vi.stubGlobal("fetch", fetchMock);

      renderWithRoute("/register");

      await user.type(screen.getByLabelText(/full name/i), "Alice Smith");
      await user.type(screen.getByLabelText(/email/i), "alice@example.com");
      await user.type(screen.getByLabelText(/password/i), "StrongPassword123!");
      await user.click(
        screen.getByRole("button", { name: /create account|register/i })
      );

      const alert = await screen.findByRole("alert");
      expect(alert).toHaveTextContent(
        /an account with this email already exists\./i
      );
      expect(
        screen.getByRole("heading", { name: /create account/i })
      ).toBeInTheDocument();
    });
  });

  describe("LoginPage (/login)", () => {
    it("submits login, stores JWT and user in localStorage/AuthContext, and navigates home", async () => {
      const user = userEvent.setup();
      const fetchMock = vi.fn((url) => {
        if (String(url).includes("/auth/login")) {
          return jsonResponse(200, {
            access_token: "jwt-token-user-1",
            token_type: "bearer",
            user: {
              id: 2,
              email: "alice@example.com",
              full_name: "Alice Smith",
              role: "user",
              created_at: "2026-12-13T10:00:00Z",
            },
          });
        }
        return jsonResponse(200, []);
      });
      vi.stubGlobal("fetch", fetchMock);

      renderWithRoute("/login");

      await user.type(screen.getByLabelText(/email/i), "  ALICE@EXAMPLE.COM  ");
      await user.type(screen.getByLabelText(/password/i), "StrongPassword123!");
      await user.click(screen.getByRole("button", { name: /sign in|login/i }));

      await waitFor(() => {
        expect(fetchMock).toHaveBeenCalledWith(
          expect.stringMatching(/\/api\/auth\/login$/),
          expect.objectContaining({ method: "POST" })
        );
      });

      const [, requestInit] = fetchMock.mock.calls.find(([url]) =>
        String(url).includes("/auth/login")
      );
      const sentBody = JSON.parse(requestInit.body);
      expect(sentBody.email.toLowerCase()).toBe("alice@example.com");
      expect(sentBody.password).toBe("StrongPassword123!");

      await waitFor(() => {
        expect(window.localStorage.getItem("event_booking_access_token")).toBe(
          "jwt-token-user-1"
        );
      });
      const storedUser = JSON.parse(
        window.localStorage.getItem("event_booking_user")
      );
      expect(storedUser).toMatchObject({
        id: 2,
        email: "alice@example.com",
        role: "user",
      });

      expect(
        await screen.findByRole("heading", { name: /event ticket booking system/i })
      ).toBeInTheDocument();
      expect(screen.getByText(/alice smith/i)).toBeInTheDocument();
    });

    it("displays backend INVALID_CREDENTIALS message on 401 without session-expired redirect", async () => {
      const user = userEvent.setup();
      const fetchMock = vi.fn(() =>
        jsonResponse(401, {
          detail: "Invalid email or password.",
          error_code: "INVALID_CREDENTIALS",
        })
      );
      vi.stubGlobal("fetch", fetchMock);

      renderWithRoute("/login");

      await user.type(screen.getByLabelText(/email/i), "alice@example.com");
      await user.type(screen.getByLabelText(/password/i), "WrongPassword!");
      await user.click(screen.getByRole("button", { name: /sign in|login/i }));

      const alert = await screen.findByRole("alert");
      expect(alert).toHaveTextContent(/invalid email or password\./i);
      expect(screen.queryByText(/session expired/i)).not.toBeInTheDocument();
      expect(window.localStorage.getItem("event_booking_access_token")).toBeNull();
    });
  });

  describe("Navbar", () => {
    it("shows Login and Register links when logged out and hides protected links", () => {
      renderWithRoute("/");

      expect(screen.getByRole("link", { name: /login/i })).toHaveAttribute(
        "href",
        "/login"
      );
      expect(screen.getByRole("link", { name: /register/i })).toHaveAttribute(
        "href",
        "/register"
      );
      expect(
        screen.queryByRole("link", { name: /my bookings/i })
      ).not.toBeInTheDocument();
      expect(screen.queryByRole("link", { name: /^admin$/i })).not.toBeInTheDocument();
      expect(
        screen.queryByRole("button", { name: /logout/i })
      ).not.toBeInTheDocument();
    });

    it("shows user info, My Bookings, and Logout for standard users while hiding Admin link", async () => {
      const user = userEvent.setup();
      setStoredAuth({
        accessToken: "jwt-standard",
        user: {
          id: 2,
          email: "alice@example.com",
          full_name: "Alice Smith",
          role: "user",
        },
      });

      renderWithRoute("/");

      expect(screen.getByText(/alice smith/i)).toBeInTheDocument();
      expect(
        screen.getByRole("link", { name: /my bookings/i })
      ).toHaveAttribute("href", "/my-bookings");
      expect(screen.queryByRole("link", { name: /^admin$/i })).not.toBeInTheDocument();
      expect(screen.queryByRole("link", { name: /login/i })).not.toBeInTheDocument();
      expect(screen.queryByRole("link", { name: /register/i })).not.toBeInTheDocument();

      await user.click(screen.getByRole("button", { name: /logout/i }));

      expect(window.localStorage.getItem("event_booking_access_token")).toBeNull();
      expect(screen.getByRole("link", { name: /login/i })).toBeInTheDocument();
      expect(screen.getByRole("link", { name: /register/i })).toBeInTheDocument();
      expect(
        screen.queryByRole("link", { name: /my bookings/i })
      ).not.toBeInTheDocument();
    });

    it("shows conditional Admin link when authenticated user has role === 'admin'", () => {
      setStoredAuth({
        accessToken: "jwt-admin",
        user: {
          id: 1,
          email: "admin@example.com",
          full_name: "Admin User",
          role: "admin",
        },
      });

      renderWithRoute("/");

      expect(screen.getByText(/admin user/i)).toBeInTheDocument();
      expect(
        screen.getByRole("link", { name: /my bookings/i })
      ).toHaveAttribute("href", "/my-bookings");
      expect(screen.getByRole("link", { name: /admin/i })).toHaveAttribute(
        "href",
        "/admin"
      );
      expect(screen.getByRole("button", { name: /logout/i })).toBeInTheDocument();
    });
  });
});
