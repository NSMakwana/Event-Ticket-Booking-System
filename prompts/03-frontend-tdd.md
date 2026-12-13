# Phase 3: Frontend React, Tailwind CSS & Vitest TDD Cycle (Prompts #82-#91)

> Raw verbatim user prompts exported chronologically from the project Antigravity development transcript (`Prompts #82-#91`).

## Prompt #82 (`2026-12-13T04:45:51Z`)

/plan Scaffold a modern, clean React + JavaScript (JSX) + Vite frontend inside `frontend/` (at the repository root alongside `backend/`). Do NOT use TypeScript—use plain `.js` and `.jsx` files with HTML5, CSS3, and Tailwind CSS.

Requirements & Setup:
1. Initialize Vite with React and JavaScript (`react` template, no TypeScript), and install:
   - `tailwindcss` (with `@tailwindcss/vite` or PostCSS—whichever is cleanest and zero-warning)
   - `react-router-dom` for client-side routing (`/`, `/login`, `/register`, `/my-bookings`, `/admin`)
   - `lucide-react` for clean, lightweight UI icons
   - `vitest`, `@testing-library/react`, `@testing-library/jest-dom`, `@testing-library/user-event`, and `jsdom` for component testing
2. Configure `vite.config.js` so:
   - `/api` proxies to `http://127.0.0.1:8000` during local development
   - Vitest runs with `environment: 'jsdom'` and a `src/test/setup.js` file importing `@testing-library/jest-dom`
3. Make the frontend deployment-ready for Vercel/Netlify:
   - In `frontend/src/api/client.js`, set `const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "/api").replace(/\/$/, "");` so local dev uses the Vite proxy and production builds use `VITE_API_BASE_URL`.
   - Include a `.env.example` documenting `VITE_API_BASE_URL=http://127.0.0.1:8000/api`.
   - Add `frontend/vercel.json` (`{ "rewrites": [{ "source": "/(.*)", "destination": "/index.html" }] }`) and `frontend/public/_redirects` (`/* /index.html 200`) so client-side routes work on page refresh in production.
4. Create a clean base directory structure inside `frontend/src/`:
   - `api/` (`client.js` configured for `API_BASE_URL`, Bearer JWT headers, and normalizing FastAPI `{ detail, error_code }` errors)
   - `context/` (`AuthContext.jsx` skeleton)
   - `pages/` and `components/`
5. Add one minimal smoke test (`src/App.test.jsx`) verifying the root app renders without crashing, and run `npm test -- --run` and `npm run build` to confirm both pass.
6. Do NOT build out the full feature pages yet—keep this step strictly to scaffolding, deployment-ready API/router config, and Vitest setup so we can follow Red-Green-Refactor for each UI feature next.

## Prompt #83 (`2026-12-13T04:48:43Z`)

Approved—proceed with the plan as written:
1. Keep the existing Tailwind CSS v3 + PostCSS configuration (`tailwindcss@^3.4.17`).
2. Configure `/`, `/login`, `/register`, `/my-bookings`, and `/admin` as primary routes in `App.jsx`, add `<Navigate>` redirect aliases for `/events -> /`, `/bookings -> /my-bookings`, and `/admin/events -> /admin`, and update `specs/03-UI-behavior.md` to match.
3. Apply the `vite.config.js` proxy fix (`target: "http://127.0.0.1:8000"`), add the Vercel/Netlify SPA routing files (`vercel.json` and `public/_redirects`), implement `client.js` and `AuthContext.jsx`, and verify `npm test -- --run` and `npm run build` both pass.

## Prompt #84 (`2026-12-13T04:58:31Z`)

Follow strict TDD (Red phase only—do NOT implement the full LoginPage, RegisterPage, or Navbar UI yet).

Create `frontend/src/pages/AuthPages.test.jsx` using Vitest and `@testing-library/react` + `@testing-library/user-event` to test:
1. **Register Form (`/register`):**
   - Renders full name, email, and password inputs plus a submit button.
   - Submits `POST /api/auth/register` with trimmed input values, shows a success confirmation or logs in/redirects to `/login` (or `/`), and renders clean inline error feedback when the API rejects with a `409` duplicate-email error.
2. **Login Form (`/login`):**
   - Renders email and password inputs plus a submit button.
   - Submits `POST /api/auth/login`, saves the returned JWT token and user into `AuthContext` / `localStorage`, and navigates to `/` (or `/admin` for admin users).
   - Displays the backend's `INVALID_CREDENTIALS` error message cleanly on a `401` failure without crashing or triggering the global session-expired redirect.
3. **Navigation Header (`Navbar`):**
   - Shows `Login` and `Register` links when logged out, and shows the user's name/email, `My Bookings`, conditional `Admin` link (only when `role === "admin"`), and `Logout` button when authenticated.

## Prompt #85 (`2026-12-13T05:04:24Z`)

Follow strict TDD (Green phase): implement `Navbar`, `LoginPage`, `RegisterPage`, and protected route wrappers (`ProtectedRoute` and `AdminRoute`) in `frontend/src/` using plain JavaScript (JSX) and Tailwind CSS so every test in `frontend/src/pages/AuthPages.test.jsx` passes.

Requirements:
1. **API Helpers (`frontend/src/api/auth.js`):**
   - Add `registerUser({ full_name, email, password })` calling `POST /auth/register` via `apiRequest`.
   - Add `loginUser({ email, password })` calling `POST /auth/login` via `apiRequest`.
2. **Navigation Header (`frontend/src/components/Navbar.jsx`):**
   - Clean, responsive Tailwind header with brand title/link to `/`, `Events` link, and auth-aware actions:
     - When logged out: `Login` and `Register` links.
     - When authenticated: displays user's `full_name` (or `email`), `My Bookings` link (`/my-bookings`), conditional `Admin` link (`/admin`, shown only when `isAdmin` / `role === "admin"`), and a `Logout` button that clears auth state and navigates to `/login`.
3. **Register Page (`frontend/src/pages/RegisterPage.jsx`):**
   - Form with labeled inputs for Full Name, Email, and Password (`minLength={8}`), plus client-side trimming before submission.
   - Calls `registerUser`, shows clear confirmation or navigates to `/login` on success, and renders an inline alert banner displaying the backend's error message (`err.message`) on failure (e.g., `409` duplicate email).
   - Includes a clean link to `/login`.
4. **Login Page (`frontend/src/pages/LoginPage.jsx`):**
   - Form with labeled inputs for Email and Password.
   - Calls `loginUser`, stores `{ token, user }` via `AuthContext.loginSession`, and redirects admins (`role === "admin"`) to `/admin` and regular users to `/`.
   - Renders an inline error alert displaying the backend's `INVALID_CREDENTIALS` message on `401` failure without triggering a session-expired redirect.
   - Includes a clean link to `/register`.
5. **Route Guards (`frontend/src/routes/ProtectedRoute.jsx` & `AdminRoute.jsx`) & `App.jsx` Wiring:**
   - Wrap `/my-bookings` with `ProtectedRoute` (redirects unauthenticated users to `/login`) and `/admin` with `AdminRoute` (redirects non-admins to `/`), and render `Navbar` across pages.

## Prompt #86 (`2026-12-13T05:13:42Z`)

Follow strict TDD (Red phase only—do NOT implement the full EventsPage or EventCard UI yet).

Create `frontend/src/pages/EventsPage.test.jsx` using Vitest and `@testing-library/react` + `@testing-library/user-event` to test the upcoming events dashboard and search/filter bar on `/`:

1. Initial Load & Event Card Rendering:
   - Calls `GET /api/events` on mount and renders each event's name, event code, venue, category badge, formatted date/time, ticket price, and remaining seats (`seats_available`).
   - Displays a clean empty-state message when no upcoming events are returned, and an inline error alert if the API request fails.
2. "Book" Button State Rules (Spec Requirement):
   - Renders an enabled `"Book"` button for an upcoming event with `seats_available > 0`.
   - Renders a **disabled** `"Book"` button when `seats_available === 0` (sold out).
   - Renders a **disabled** `"Book"` button when `date_time` is in the past or at/before the current time (`new Date(event.date_time) <= new Date()`).
3. Search & Multi-Filter Controls:
   - Provides inputs/controls matching `GET /api/events/search` query params (`name`, `venue`, `category`, `start_date`, `end_date`, `min_price`, `max_price`) plus a `Clear` / `Reset` button.
   - Submitting or applying filters calls `GET /api/events/search` with only non-empty filter parameters (converting local date inputs to ISO-8601 UTC strings if needed) and renders the filtered results.
   - Clicking `Reset` clears all filter inputs and reloads `GET /api/events`.

## Prompt #87 (`2026-12-13T05:18:30Z`)

yes but only implement Green phase (events.js/eventsApi.js, EventCard.jsx, EventFilters.jsx, and EventsDashboardPage.jsx)

## Prompt #88 (`2026-12-13T05:21:59Z`)

do NOT implement the booking modal or MyBookingsPage UI yet

Create `frontend/src/pages/BookingFlow.test.jsx` using Vitest and `@testing-library/react` + `@testing-library/user-event` to test both the ticket booking interaction on `EventsPage` and the `/my-bookings` page:

1. Ticket Booking Flow (`EventsPage` + `BookModal`):
   - Clicking `"Book"` on an available upcoming event opens a booking modal/drawer (or prompts login if unauthenticated).
   - Displays the event name, unit `ticket_price`, available seats (`seats_available`), a ticket quantity input (`min=1`, `max=event.seats_available`), and a live calculated total price (`ticket_price * tickets`).
   - Submitting calls `POST /api/events/{id}/book` with `{ tickets }`, closes the modal, shows a confirmation message, and updates the displayed `seats_available` count (or disables `"Book"` if remaining seats hit `0`).
   - Displays a clean inline error alert if the backend rejects the booking (e.g., `409 INSUFFICIENT_SEATS` or `400 EVENT_IN_PAST`).

2. My Bookings Page (`/my-bookings`):
   - Calls `GET /api/bookings/me` on mount and renders each booking's event name, venue, formatted event date/time, ticket count, `total_price`, booking timestamp (`booked_at`), and status badge (`confirmed` vs. `cancelled`).
   - Displays an empty-state message with a link back to `/` when the user has no bookings.
   - **Conditional `"Cancel"` Button Rules:
     - Renders an active `"Cancel"` button when `booking.status === "confirmed"` and the event has not started yet (`new Date(booking.event.date_time) > new Date()`).
     - Hides or disables `"Cancel"` when `booking.status === "cancelled"` or when the event has already started (`new Date(booking.event.date_time) <= new Date()`).
   - Clicking `"Cancel"` calls `POST /api/bookings/{id}/cancel` and updates the booking's status badge to `cancelled` (removing/disabling the `"Cancel"` button).

## Prompt #89 (`2026-12-13T05:23:28Z`)

Implement green phase

## Prompt #90 (`2026-12-13T05:56:27Z`)

do NOT implement the full AdminPage or event management forms yet

Create `frontend/src/pages/AdminPage.test.jsx` using Vitest and `@testing-library/react` + `@testing-library/user-event` to test the Admin event management workspace on `/admin`:

1. Event List & Access:
   - Loads upcoming events via `GET /api/events` on mount and renders each event's code, name, venue, category, formatted date/time, `ticket_price`, and `seats_available`, along with actions for Edit, Add Seats, and Delete.

2. **Create Event (`POST /api/events`):**
   - Renders a form/modal with inputs for `event_code`, `name`, `venue`, `category` (`concert`, `conference`, `sports`, `theatre`), `date_time`, `ticket_price`, and `seats_available`.
   - Submits `POST /api/events` with properly formatted payload (converting local datetime input to ISO-8601 UTC string and numeric price/seats), adds the created event to the displayed list, and shows a clean inline error alert if the backend returns `409 DUPLICATE_EVENT_CODE` or `400 EVENT_IN_PAST`.

3. Update Event (`PUT /api/events/{id}`):
   - Selecting Edit populates the form with the selected event's current values, submits `PUT /api/events/{id}` on save, updates the displayed event row/card, and surfaces inline error messages on `409` or `400` failures.

4. **Add Seats (`POST /api/events/{id}/add-seats`):**
   - Allows entering a positive integer seat count (`{ seats }`), calls `POST /api/events/{id}/add-seats`, updates `seats_available` in the UI, and displays an inline error alert if the backend rejects with `400 EVENT_IN_PAST`.

5. Delete Event (`DELETE /api/events/{id}`):
   - Clicking Delete calls `DELETE /api/events/{id}` and removes the event from the displayed list on success.
   - Displays a clear inline error alert without removing the event when the backend returns `409 EVENT_HAS_BOOKINGS`.

## Prompt #91 (`2026-12-13T05:58:24Z`)

implement green phase
