# 03 — Frontend UI Behavior & State Specification

This document defines the React + Vite + Tailwind CSS frontend routes, views, state transitions, button/action rules, loading/empty/error handling, and exact API field bindings corresponding to [02-api.md](file:///d:/Nency/Placement/Incubyte%20Off%20Campus%20Drive/Event-Ticket-Booking-System/specs/02-api.md).

---

## 1. Routes, Access Guards & Global Navigation

### 1.1 Route Table

| Route | View Name | Access Rule | Redirect / Fallback Behavior |
| :--- | :--- | :--- | :--- |
| `/` | Upcoming Events Dashboard | `Public` | Primary home route rendering upcoming events and search/filter controls (`EventsDashboardPage`). |
| `/events` | Legacy Alias | `Public` | Redirects to `/`. |
| `/login` | Login View | `Public` (Guest preferred) | If already authenticated (`user !== null`), redirects to `/`. |
| `/register` | Register View | `Public` (Guest preferred) | If already authenticated (`user !== null`), redirects to `/`. |
| `/my-bookings` | My Bookings View | `Authenticated User` | If unauthenticated, redirects to `/login` preserving intended route. |
| `/bookings` | Legacy Alias | `Public` / Alias | Redirects to `/my-bookings`. |
| `/admin` | Admin Event Management | `Admin Only` (`role === "admin"`) | If unauthenticated -> redirects to `/login`. If `user.role !== "admin"` -> redirects to `/` with warning toast `"Admin access required."`. |
| `/admin/events` | Legacy Alias | `Public` / Alias | Redirects to `/admin`. |

### 1.2 Auth Session & HTTP Client Behavior

- **Session Persistence**: Stores `access_token` (`string`) and `user` (`UserResponse` object: `{ id, email, full_name, role, created_at }`) in Auth Context + `localStorage`.
- **Header Injection**: Every authenticated API call attaches `Authorization: Bearer <access_token>`.
- **Session Expiry (`401`)**: For any endpoint **other than** `POST /api/auth/login`, an HTTP `401` (`UNAUTHORIZED`) clears stored auth state (`access_token`, `user`), displays `"Session expired. Please log in again."`, and redirects to `/login`.
- **Logout**: Clears `access_token` and `user` locally and navigates to `/` (or `/login` if currently on `/my-bookings` or `/admin`).

### 1.3 Global Navigation Bar Visibility Matrix

| UI Element | Unauthenticated (`user === null`) | Standard User (`role === "user"`) | Admin (`role === "admin"`) |
| :--- | :--- | :--- | :--- |
| Brand / `Upcoming Events` (`/`) | Visible | Visible | Visible |
| `My Bookings` (`/my-bookings`) | Hidden | Visible | Visible |
| `Manage Events` (`/admin`) | Hidden | Hidden | Visible |
| `Login` (`/login`) & `Register` (`/register`) | Visible | Hidden | Hidden |
| User Info (`user.full_name`, `user.role` badge) & `Logout` | Hidden | Visible | Visible |

---

## 2. View Specifications & API Bindings

### 2.1 Login & Register Views (`/login`, `/register`)

#### Login View (`/login`) -> `POST /api/auth/login`
- **Form Fields**:
  - `email` (`type="email"`, required) -> request `body.email`
  - `password` (`type="password"`, required) -> request `body.password`
- **Submit Button (`"Sign In"`) State**:
  - **Disabled** when `email.trim() === ""`, `password === ""`, or request is in-flight (`isSubmitting === true`, label `"Signing in..."`).
- **Response Handling**:
  - `200 OK`: Store `response.access_token` and `response.user`; redirect to previous protected route (if present) or `/`.
  - `401 INVALID_CREDENTIALS`: Display inline form error alert with `response.detail` (`"Invalid email or password."`).
  - `422 VALIDATION_ERROR`: Render `errors[]` field messages under corresponding inputs.

#### Register View (`/register`) -> `POST /api/auth/register`
- **Form Fields** (no `role` field is rendered or submitted):
  - `full_name` (`type="text"`, trimmed `1..120` chars) -> request `body.full_name`
  - `email` (`type="email"`, valid email) -> request `body.email`
  - `password` (`type="password"`, `8..128` chars, non-whitespace) -> request `body.password`
- **Submit Button (`"Create Account"`) State**:
  - **Disabled** when client validation fails (`full_name.trim().length < 1`, invalid email, `password.length < 8`, `password.trim().length === 0`) or `isSubmitting === true` (label `"Creating account..."`).
- **Response Handling**:
  - `201 Created`: Navigate to `/login` with banner `"Account created successfully. Please sign in."`.
  - `409 DUPLICATE_EMAIL`: Show inline error alert with `response.detail` (`"An account with this email already exists."`).
  - `422 VALIDATION_ERROR`: Show field-level errors from `response.errors[]`.

---

### 2.2 Upcoming Events Dashboard (`/`)

#### Initial Load & Search/Multi-Filter Bar
- **Initial Load**: Calls `GET /api/events` on mount and renders returned `EventResponse[]`.
- **Filter Controls -> `GET /api/events/search` Query Params**:
  | Control | Input Type | Query Param | Client Validation / Formatting |
  | :--- | :--- | :--- | :--- |
  | Event Name | Text input | `name` | Omitted if `trim() === ""`. |
  | Venue | Text input | `venue` | Omitted if `trim() === ""`. |
  | Category | Select dropdown | `category` | Options: `All` (omitted), `"concert"`, `"conference"`, `"sports"`, `"theatre"`. |
  | Start Date/Time | Datetime-local input | `start_date` | Converted to UTC ISO-8601 `Z` string (`new Date(val).toISOString()`). Omitted if empty. |
  | End Date/Time | Datetime-local input | `end_date` | Converted to UTC ISO-8601 `Z` string (`new Date(val).toISOString()`). Omitted if empty. |
  | Min Price | Number input (`min=0`, `step="0.01"`) | `min_price` | Numeric `>= 0`. Omitted if empty. |
  | Max Price | Number input (`min=0`, `step="0.01"`) | `max_price` | Numeric `>= 0`. Omitted if empty. |
- **Filter Validation & Actions**:
  - If `start_date > end_date` or `min_price > max_price` or negative price entered: show inline filter error and disable `"Search"` submit.
  - Clicking `"Search"` calls `GET /api/events/search` with active non-empty params. (If all filters are empty, calls `GET /api/events`).
  - Clicking `"Reset Filters"` clears all filter fields and fetches `GET /api/events`.

#### Event Card Bindings (`EventResponse`)
| UI Element | API Field Binding | Display Rule |
| :--- | :--- | :--- |
| Event Code Badge | `event.event_code` | Exact string (e.g., `EVT-2026-001`). |
| Event Title | `event.name` | Heading text. |
| Category Tag | `event.category` | Capitalized label (`Concert`, `Conference`, `Sports`, `Theatre`). |
| Venue | `event.venue` | Text with venue label/icon. |
| Date & Time | `event.date_time` | Formatted readable local date/time from UTC ISO string. |
| Ticket Price | `event.ticket_price` | `"Free"` when `0`, otherwise formatted currency (`$75.50`). |
| Seats Remaining | `event.seats_available` | `"Sold Out"` badge when `0`; otherwise `"<N> seats available"`. |

#### Booking Flow & `"Book"` Button State Matrix
Each event card provides ticket booking controls (inline or modal triggered per card) calling `POST /api/events/:id/book` with `{ "tickets": <int> }`:

- **Ticket Quantity Input (`tickets`)**:
  - Defaults to `1`.
  - Live Total Preview: displays `(event.ticket_price * Number(tickets)).toFixed(2)` when `tickets` is a valid positive integer.
- **Unauthenticated Visitor (`user === null`)**:
  - Instead of submitting a booking request, the card action displays `"Login to Book"` (or clicking navigates to `/login` with return path `/`).
- **Authenticated User (`role === "user"` or `"admin"`) — Exact `"Book"` Button State Rules**:
  | Condition | `"Book"` Button State | UI Feedback |
  | :--- | :--- | :--- |
  | `event.seats_available === 0` | **Disabled** | Label/badge shows `"Sold Out"`; ticket input disabled. |
  | `new Date(event.date_time) <= new Date()` | **Disabled** | Shows `"Event Ended / Past Event"`. |
  | `tickets` empty, non-integer (`1.5`), `< 1`, or `> event.seats_available` | **Disabled** | Inline validation message (e.g., `"Enter a whole number from 1 to <seats_available>."`). |
  | Booking request in-flight for this event | **Disabled** | Button label `"Booking..."` with loading indicator. |
  | Authenticated, upcoming event, `seats_available >= 1`, valid whole `1 <= tickets <= seats_available`, not in-flight | **Enabled** | Clicking submits `POST /api/events/:id/book`. |
- **Post-Booking Behavior**:
  - `201 Created`: Updates card `seats_available` (decrements by `response.tickets` or refreshes events list), resets quantity to `1`, shows confirmation banner (`"Booked <tickets> ticket(s) for <event.name>. Total: $<total_price>."`) with link to `/my-bookings`.
  - `409 INSUFFICIENT_SEATS` or `400 EVENT_IN_PAST`: Shows error alert with `response.detail` and refreshes `GET /api/events` (or active search) so stale inventory updates.

#### Dashboard States (Loading / Empty / Error)
- **Loading**: Displays card skeleton placeholders while fetching `GET /api/events` or `GET /api/events/search`.
- **Empty (no filters)**: `"No upcoming events available."`
- **Empty (filters active)**: `"No events match your search criteria."` + `"Reset Filters"` button.
- **Error**: Dismissible error banner displaying API `detail` (or network fallback `"Unable to load events. Please try again."`) + `"Retry"` button.

---

### 2.3 My Bookings View (`/my-bookings`)

#### Initial Load & Field Bindings (`GET /api/bookings/me`)
Fetches `GET /api/bookings/me` on mount (sorted newest `booked_at` first per API). Each booking row/card binds:

| UI Element | API Field Binding | Display Rule |
| :--- | :--- | :--- |
| Booking Reference | `booking.id` | `#<id>` |
| Event Name & Code | `booking.event.name`, `booking.event.event_code` | Event title + code badge. |
| Venue & Category | `booking.event.venue`, `booking.event.category` | Venue text + category pill. |
| Event Start Time | `booking.event.date_time` | Formatted readable date/time. |
| Tickets Booked | `booking.tickets` | Integer count (e.g., `2 tickets`). |
| Unit Price Snapshot | `booking.unit_price` | Price locked at booking time (`$75.50`). |
| Total Price Snapshot | `booking.total_price` | Immutable total (`$151.00`). |
| Booked Timestamp | `booking.booked_at` | Formatted booking timestamp. |
| Status Badge | `booking.status` | `"Confirmed"` (`confirmed`) or `"Cancelled"` (`cancelled`). |
| Cancelled Timestamp | `booking.cancelled_at` | Shown only when `booking.status === "cancelled"` and `cancelled_at !== null`. |

#### Exact `"Cancel"` Button Visibility & Enabled State Matrix
| `booking.status` | Event Timing (`new Date(booking.event.date_time)`) | Cancel Request In-Flight | `"Cancel Booking"` Control Rule |
| :--- | :--- | :--- | :--- |
| `"confirmed"` | `> now` (upcoming) | `false` | **Visible & Enabled** |
| `"confirmed"` | `> now` (upcoming) | `true` | **Visible & Disabled** (`"Cancelling..."` spinner) |
| `"confirmed"` | `<= now` (started/past) | Any | **Hidden** (displays muted status label `"Event Started — Cancellation Closed"`) |
| `"cancelled"` | Any | Any | **Hidden** (displays `"Cancelled"` badge + `cancelled_at`) |

#### Cancel Flow (`POST /api/bookings/:id/cancel`)
1. User clicks `"Cancel Booking"` -> opens confirmation prompt (`"Cancel booking #<id> for <event.name>? Your <tickets> seat(s) will be released."`).
2. On confirm -> dispatches `POST /api/bookings/:id/cancel`.
3. `200 OK`: Replaces booking record in local state with returned `BookingResponse` (`status: "cancelled"`, `cancelled_at` set) and displays success toast `"Booking cancelled successfully."`.
4. `409 BOOKING_ALREADY_CANCELLED` / `400 CANCELLATION_WINDOW_CLOSED` / `403 NOT_BOOKING_OWNER` / `404 BOOKING_NOT_FOUND`: Displays error alert with `response.detail` and refetches `GET /api/bookings/me`.

#### My Bookings States (Loading / Empty / Error)
- **Loading**: Skeleton rows / spinner while `GET /api/bookings/me` is pending.
- **Empty (`[]`)**: `"You haven't booked any tickets yet."` + CTA link `"Explore Upcoming Events"` (`/`).
- **Error**: Error banner with `detail` + `"Retry"` button.

---

### 2.4 Admin Event Management View (`/admin`)

#### Role-Based Visibility & Access Rules
- Navigation link `"Manage Events"` and `/admin` route are accessible **only** when `user !== null && user.role === "admin"`.
- Event management actions (**Create Event**, **Edit**, **Add Seats**, **Delete**) are **never rendered** for `user === null` or `user.role === "user"`.

#### Admin Event Table Bindings
Fetches `GET /api/events` on mount (ordered by `date_time ASC`). Displays `EventResponse` columns: `event_code`, `name`, `venue`, `category`, `date_time`, `ticket_price`, `seats_available`, and Actions (`Edit`, `Add Seats`, `Delete`).

#### Admin Action Forms & Rules

1. **Create Event (`POST /api/events`)**
   - Triggered by `"+ Create Event"` button -> modal/drawer form.
   - Fields: `event_code`, `name`, `venue`, `category` (`concert | conference | sports | theatre`), `date_time` (local datetime converted to UTC ISO-8601 `Z`), `ticket_price` (`>= 0`, 2 decimals), `seats_available` (strict whole integer `>= 0`).
   - Submit disabled if client validation fails or `isSubmitting === true`.
   - `201 Created`: Closes modal, adds/refreshes event list, shows `"Event created."` toast.
   - `409 DUPLICATE_EVENT_CODE` / `400 EVENT_IN_PAST` / `422 VALIDATION_ERROR`: Renders `response.detail` (and `errors[]`) inside modal without closing or losing user input.

2. **Edit Event (`PUT /api/events/:id`)**
   - Triggered by `"Edit"` row button -> modal pre-populated with selected `EventResponse`.
   - Same field validation and UTC conversion as Create Event.
   - `200 OK`: Updates row in state, closes modal, shows `"Event updated."` toast.
   - `409 DUPLICATE_EVENT_CODE` / `400 EVENT_IN_PAST` / `404 EVENT_NOT_FOUND` / `422 VALIDATION_ERROR`: Displays `response.detail` in modal.

3. **Add Seats (`POST /api/events/:id/add-seats`)**
   - Triggered by `"Add Seats"` row button -> compact modal/popover displaying current `seats_available` and numeric input `seats`.
   - `"Confirm Add Seats"` button **Disabled** when `seats` is empty, non-integer, `< 1`, or request is in-flight.
   - `200 OK`: Updates row's `seats_available` to `response.seats_available`, closes modal, shows `"Added <seats> seats."` toast.
   - `400 EVENT_IN_PAST` / `404 EVENT_NOT_FOUND` / `422 VALIDATION_ERROR`: Displays `response.detail` in modal.

4. **Delete Event (`DELETE /api/events/:id`)**
   - Triggered by `"Delete"` row button -> confirmation dialog (`"Delete <event.name> (<event.event_code>)? This cannot be undone."`).
   - Confirm button disabled while deletion is in-flight.
   - `200 OK`: Removes event from list, closes dialog, shows `"Event deleted."` toast.
   - `409 EVENT_HAS_BOOKINGS`: Closes confirmation (or keeps inline alert) and displays prominent error banner `"Cannot delete an event that has existing bookings."`.
   - `404 EVENT_NOT_FOUND`: Shows error banner and refreshes event list.

#### Admin View States (Loading / Empty / Error)
- **Loading**: Table skeleton rows / spinner while loading events.
- **Empty (`[]`)**: `"No upcoming events found."` + `"+ Create Event"` CTA.
- **Error**: Error banner with `detail` + `"Retry"` button.

---

## 3. Cross-View Error Code Binding Summary

| HTTP Status | `error_code` (from `02-api.md`) | Frontend Handling |
| :--- | :--- | :--- |
| `400` | `EVENT_IN_PAST` | Inline/banner alert with `detail`; dashboard/admin refreshes events list. |
| `400` | `CANCELLATION_WINDOW_CLOSED` | Inline alert with `detail`; My Bookings refreshes `/api/bookings/me`. |
| `401` | `INVALID_CREDENTIALS` | Inline Login form error (`detail`); does not redirect. |
| `401` | `UNAUTHORIZED` | Clears auth session, shows expiry notice, redirects to `/login`. |
| `403` | `ADMIN_REQUIRED` | Redirects non-admin to `/` with `"Admin access required."` banner. |
| `403` | `NOT_BOOKING_OWNER` | Error alert with `detail` on My Bookings. |
| `404` | `EVENT_NOT_FOUND` / `BOOKING_NOT_FOUND` | Error alert with `detail` and list refresh. |
| `409` | `DUPLICATE_EMAIL` | Inline error on Register form (`detail`). |
| `409` | `DUPLICATE_EVENT_CODE` | Inline error inside Admin Create/Edit Event modal (`detail`). |
| `409` | `INSUFFICIENT_SEATS` | Error alert on Event Card + automatic events refresh. |
| `409` | `BOOKING_ALREADY_CANCELLED` | Error alert on My Bookings + automatic bookings refresh. |
| `409` | `EVENT_HAS_BOOKINGS` | Error alert on Admin Event Management (`"Cannot delete an event that has existing bookings."`). |
| `422` | `VALIDATION_ERROR` | Maps `errors[].field` and `errors[].message` to matching form inputs; falls back to `detail`. |
