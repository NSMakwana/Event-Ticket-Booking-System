# 02 — REST API Contract Specification

This document defines the exact HTTP REST API contract for the **Event Ticket Booking System**, aligned with [01-domain-and-rules.md](file:///d:/Nency/Placement/Incubyte%20Off%20Campus%20Drive/Event-Ticket-Booking-System/specs/01-domain-and-rules.md).

---

## 1. Global API Conventions

### 1.1 Transport, Serialization & Auth
- **Base Prefix**: `/api`
- **Content-Type**: `application/json; charset=utf-8`
- **Timestamps**: All response datetimes are UTC ISO-8601 formatted ending in `Z` (e.g., `"2026-12-25T19:00:00Z"`). All request datetimes MUST include a timezone offset (`Z` or `±HH:MM`); naive datetimes fail with `422`.
- **Money Fields**: `ticket_price`, `unit_price`, and `total_price` are serialized as JSON `number` values rounded to 2 decimal places (`>= 0`). Input numbers with `> 2` decimal places fail with `422`.
- **Strict Request Schemas**: All JSON request bodies enforce `extra="forbid"`; unknown fields fail with `422`.
- **Strict Integer Fields**: `tickets`, `seats`, and `seats_available` reject booleans (`true`/`false`), non-integer floats (`1.5`, `2.0`), and strings (`"2"`) with `422`.
- **JWT Authentication**:
  - Header: `Authorization: Bearer <access_token>`
  - Algorithm: `HS256`
  - Required Claims: `sub` (`str(user.id)`), `email` (`str`), `role` (`"user" | "admin"`), `iat` (`int`), `exp` (`int`).
- **Path Parameters (`:id`)**: Positive integer `>= 1`. Non-integer or `<= 0` IDs fail with `422`.
- **FastAPI Route Registration Order**: `GET /api/events/search` MUST be registered **before** any `/api/events/{event_id}` route so `"search"` is never parsed as `event_id`.

### 1.2 Standard Error Response Contracts

#### Domain, Auth, Conflict & Not-Found Errors (`400`, `401`, `403`, `404`, `409`)
```json
{
  "detail": "Human-readable description of the error.",
  "error_code": "MACHINE_READABLE_CODE"
}
```

#### Request & Parameter Validation Errors (`422`)
A global FastAPI `RequestValidationError` handler normalizes Pydantic/FastAPI validation failures into:
```json
{
  "detail": "Request validation failed.",
  "error_code": "VALIDATION_ERROR",
  "errors": [
    {
      "field": "body.tickets",
      "message": "Input should be greater than or equal to 1",
      "type": "greater_than_equal"
    }
  ]
}
```

### 1.3 Endpoint Summary Matrix

| # | Method & Path | Auth / Role | Success Code |
| :--- | :--- | :--- | :--- |
| 1 | `POST /api/auth/register` | `Public` | `201 Created` |
| 2 | `POST /api/auth/login` | `Public` | `200 OK` |
| 3 | `POST /api/events` | `Admin Only` | `201 Created` |
| 4 | `GET /api/events` | `Public` | `200 OK` |
| 5 | `GET /api/events/search` | `Public` | `200 OK` |
| 6 | `PUT /api/events/:id` | `Admin Only` | `200 OK` |
| 7 | `DELETE /api/events/:id` | `Admin Only` | `200 OK` |
| 8 | `POST /api/events/:id/book` | `Authenticated User` | `201 Created` |
| 9 | `POST /api/events/:id/add-seats` | `Admin Only` | `200 OK` |
| 10 | `GET /api/bookings/me` | `Authenticated User` | `200 OK` |
| 11 | `POST /api/bookings/:id/cancel` | `Authenticated User` (Owner Only) | `200 OK` |

---

## 2. Shared Response Schemas

### `UserSummary` (nested in `BookingResponse`)
```json
{
  "id": 2,
  "email": "alice@example.com",
  "full_name": "Alice Smith"
}
```

### `UserResponse`
```json
{
  "id": 2,
  "email": "alice@example.com",
  "full_name": "Alice Smith",
  "role": "user",
  "created_at": "2026-12-12T08:00:00Z"
}
```

### `EventResponse`
```json
{
  "id": 1,
  "event_code": "EVT-2026-001",
  "name": "Winter Jazz Gala",
  "venue": "Symphony Hall",
  "category": "concert",
  "date_time": "2026-12-25T19:00:00Z",
  "ticket_price": 75.5,
  "seats_available": 200,
  "created_at": "2026-12-12T08:10:00Z",
  "updated_at": "2026-12-12T08:10:00Z"
}
```

### `EventSummary` (nested in `BookingResponse`)
```json
{
  "id": 1,
  "event_code": "EVT-2026-001",
  "name": "Winter Jazz Gala",
  "venue": "Symphony Hall",
  "category": "concert",
  "date_time": "2026-12-25T19:00:00Z",
  "ticket_price": 75.5
}
```

### `BookingResponse`
```json
{
  "id": 10,
  "user_id": 2,
  "event_id": 1,
  "tickets": 2,
  "unit_price": 75.5,
  "total_price": 151.0,
  "booked_at": "2026-12-12T08:30:00Z",
  "status": "confirmed",
  "cancelled_at": null,
  "user": {
    "id": 2,
    "email": "alice@example.com",
    "full_name": "Alice Smith"
  },
  "event": {
    "id": 1,
    "event_code": "EVT-2026-001",
    "name": "Winter Jazz Gala",
    "venue": "Symphony Hall",
    "category": "concert",
    "date_time": "2026-12-25T19:00:00Z",
    "ticket_price": 75.5
  }
}
```

---

## 3. Endpoint Specifications

---

### 3.1 `POST /api/auth/register`

- **Auth / Role**: `Public`
- **Query Parameters**: None
- **Request Body**:
  | Field | Type | Constraints |
  | :--- | :--- | :--- |
  | `email` | `string` | Required, valid email, max 255 chars; normalized `strip().lower()`. |
  | `full_name` | `string` | Required, trimmed `1..120` chars. |
  | `password` | `string` | Required, `8..128` chars, must contain non-whitespace characters. |

  ```json
  {
    "email": "alice@example.com",
    "full_name": "Alice Smith",
    "password": "StrongPassword123!"
  }
  ```

- **Success Response (`201 Created`)**: `UserResponse` (`role` is always `"user"`).
  ```json
  {
    "id": 2,
    "email": "alice@example.com",
    "full_name": "Alice Smith",
    "role": "user",
    "created_at": "2026-12-12T08:00:00Z"
  }
  ```

- **Error Responses**:
  | Status | `error_code` | Condition | Example `detail` |
  | :--- | :--- | :--- | :--- |
  | `409` | `DUPLICATE_EMAIL` | Normalized `email` already exists. | `"An account with this email already exists."` |
  | `422` | `VALIDATION_ERROR` | Invalid email, empty `full_name`, `password` `< 8` chars, missing field, or unexpected field (including `role`). | `"Request validation failed."` |

---

### 3.2 `POST /api/auth/login`

- **Auth / Role**: `Public`
- **Query Parameters**: None
- **Request Body**:
  | Field | Type | Constraints |
  | :--- | :--- | :--- |
  | `email` | `string` | Required, valid email; normalized `strip().lower()`. |
  | `password` | `string` | Required, non-empty string (`min_length=1`). |

  ```json
  {
    "email": "alice@example.com",
    "password": "StrongPassword123!"
  }
  ```

- **Success Response (`200 OK`)**:
  ```json
  {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer",
    "user": {
      "id": 2,
      "email": "alice@example.com",
      "full_name": "Alice Smith",
      "role": "user",
      "created_at": "2026-12-12T08:00:00Z"
    }
  }
  ```

- **Error Responses**:
  | Status | `error_code` | Condition | Example `detail` |
  | :--- | :--- | :--- | :--- |
  | `401` | `INVALID_CREDENTIALS` | Email not found or password hash mismatch. | `"Invalid email or password."` |
  | `422` | `VALIDATION_ERROR` | Malformed email, empty/missing password, or unexpected field. | `"Request validation failed."` |

---

### 3.3 `POST /api/events`

- **Auth / Role**: `Admin Only` (`role == "admin"`)
- **Query Parameters**: None
- **Request Body**:
  | Field | Type | Constraints |
  | :--- | :--- | :--- |
  | `event_code` | `string` | Required, trimmed `1..50` chars. |
  | `name` | `string` | Required, trimmed `1..200` chars. |
  | `venue` | `string` | Required, trimmed `1..200` chars. |
  | `category` | `string` | Required, enum: `"concert" \| "conference" \| "sports" \| "theatre"`. |
  | `date_time` | `string` | Required, timezone-aware ISO-8601 timestamp; must be `> now_utc`. |
  | `ticket_price` | `number` | Required, `>= 0` and `<= 99999999.99`, max 2 decimal places, rejects `bool`. |
  | `seats_available` | `integer` | Required, strict integer `>= 0`, rejects `bool`/float. |

  ```json
  {
    "event_code": "EVT-2026-001",
    "name": "Winter Jazz Gala",
    "venue": "Symphony Hall",
    "category": "concert",
    "date_time": "2026-12-25T19:00:00Z",
    "ticket_price": 75.50,
    "seats_available": 200
  }
  ```

- **Success Response (`201 Created`)**: `EventResponse`.
- **Error Responses**:
  | Status | `error_code` | Condition | Example `detail` |
  | :--- | :--- | :--- | :--- |
  | `400` | `EVENT_IN_PAST` | `date_time <= now_utc`. | `"Event date_time must be in the future."` |
  | `401` | `UNAUTHORIZED` | Missing, malformed, or expired Bearer token. | `"Authentication credentials were not provided or are invalid."` |
  | `403` | `ADMIN_REQUIRED` | Authenticated user has `role != "admin"`. | `"Admin privileges are required for this action."` |
  | `409` | `DUPLICATE_EVENT_CODE` | Existing event shares `LOWER(event_code)`. | `"An event with this event_code already exists."` |
  | `422` | `VALIDATION_ERROR` | Missing field, invalid category, naive datetime, negative/invalid price or seats, extra fields. | `"Request validation failed."` |

---

### 3.4 `GET /api/events`

- **Auth / Role**: `Public`
- **Query Parameters**: None
- **Behavior**: Returns ONLY upcoming events (`event.date_time > now_utc`), sorted by `date_time ASC, id ASC`.
- **Request Body**: None
- **Success Response (`200 OK`)**: Array of `EventResponse` (`[]` if no upcoming events exist).
  ```json
  [
    {
      "id": 1,
      "event_code": "EVT-2026-001",
      "name": "Winter Jazz Gala",
      "venue": "Symphony Hall",
      "category": "concert",
      "date_time": "2026-12-25T19:00:00Z",
      "ticket_price": 75.5,
      "seats_available": 200,
      "created_at": "2026-12-12T08:10:00Z",
      "updated_at": "2026-12-12T08:10:00Z"
    }
  ]
  ```
- **Error Responses**: None under normal invocation.

---

### 3.5 `GET /api/events/search`

- **Auth / Role**: `Public`
- **Query Parameters** (all optional, combined with logical `AND`):
  | Param | Type | Filtering & Validation Rule |
  | :--- | :--- | :--- |
  | `name` | `string` | Case-insensitive substring match (`ILIKE '%<name>%'`); trimmed, ignored if empty. |
  | `venue` | `string` | Case-insensitive substring match (`ILIKE '%<venue>%'`); trimmed, ignored if empty. |
  | `category` | `string` | Exact match against `"concert" \| "conference" \| "sports" \| "theatre"`. |
  | `start_date` | `string` | Timezone-aware ISO-8601 datetime (`event.date_time >= start_date`). |
  | `end_date` | `string` | Timezone-aware ISO-8601 datetime (`event.date_time <= end_date`). |
  | `min_price` | `number` | `>= 0` (`event.ticket_price >= min_price`). |
  | `max_price` | `number` | `>= 0` (`event.ticket_price <= max_price`). |

- **Temporal Default Behavior**:
  - If NEITHER `start_date` NOR `end_date` is provided, results are restricted to upcoming events (`event.date_time > now_utc`).
  - If `start_date` and/or `end_date` is provided, the explicit range applies (`>= start_date` and/or `<= end_date`).
- **Sorting**: `date_time ASC, id ASC`.
- **Request Body**: None
- **Success Response (`200 OK`)**: Array of `EventResponse` (`[]` if no match).
- **Error Responses**:
  | Status | `error_code` | Condition | Example `detail` |
  | :--- | :--- | :--- | :--- |
  | `422` | `VALIDATION_ERROR` | Invalid `category`, naive/malformed `start_date` or `end_date`, `start_date > end_date`, negative/invalid `min_price`/`max_price`, or `min_price > max_price`. | `"Request validation failed."` |

---

### 3.6 `PUT /api/events/:id`

- **Auth / Role**: `Admin Only` (`role == "admin"`)
- **Path Parameters**: `id` (`integer >= 1`)
- **Query Parameters**: None
- **Request Body** (`extra="forbid"`):
  Same field schema and validation rules as `POST /api/events` (`event_code`, `name`, `venue`, `category`, `date_time`, `ticket_price`, `seats_available`).
- **Success Response (`200 OK`)**: Updated `EventResponse` (with refreshed `updated_at`). Existing bookings retain their original `unit_price` and `total_price`.
- **Error Responses**:
  | Status | `error_code` | Condition | Example `detail` |
  | :--- | :--- | :--- | :--- |
  | `400` | `EVENT_IN_PAST` | Existing event has `date_time <= now_utc` OR payload `date_time <= now_utc`. | `"Past events cannot be modified and date_time must be in the future."` |
  | `401` | `UNAUTHORIZED` | Missing, invalid, or expired Bearer token. | `"Authentication credentials were not provided or are invalid."` |
  | `403` | `ADMIN_REQUIRED` | Authenticated user has `role != "admin"`. | `"Admin privileges are required for this action."` |
  | `404` | `EVENT_NOT_FOUND` | No event exists with `id`. | `"Event not found."` |
  | `409` | `DUPLICATE_EVENT_CODE` | Another event (`other.id != id`) already uses `LOWER(event_code)`. | `"An event with this event_code already exists."` |
  | `422` | `VALIDATION_ERROR` | Invalid `:id` path param or invalid request body. | `"Request validation failed."` |

---

### 3.7 `DELETE /api/events/:id`

- **Auth / Role**: `Admin Only` (`role == "admin"`)
- **Path Parameters**: `id` (`integer >= 1`)
- **Query Parameters**: None
- **Request Body**: None
- **Success Response (`200 OK`)**:
  ```json
  {
    "message": "Event deleted successfully",
    "id": 1
  }
  ```
- **Error Responses**:
  | Status | `error_code` | Condition | Example `detail` |
  | :--- | :--- | :--- | :--- |
  | `401` | `UNAUTHORIZED` | Missing, invalid, or expired Bearer token. | `"Authentication credentials were not provided or are invalid."` |
  | `403` | `ADMIN_REQUIRED` | Authenticated user has `role != "admin"`. | `"Admin privileges are required for this action."` |
  | `404` | `EVENT_NOT_FOUND` | No event exists with `id`. | `"Event not found."` |
  | `409` | `EVENT_HAS_BOOKINGS` | One or more bookings (`confirmed` or `cancelled`) reference `event_id = id`. | `"Cannot delete an event that has existing bookings."` |
  | `422` | `VALIDATION_ERROR` | Invalid `:id` (`<= 0` or non-integer). | `"Request validation failed."` |

---

### 3.8 `POST /api/events/:id/book`

- **Auth / Role**: `Authenticated User` (`user` or `admin`)
- **Path Parameters**: `id` (`integer >= 1`)
- **Query Parameters**: None
- **Request Body** (`extra="forbid"`):
  | Field | Type | Constraints |
  | :--- | :--- | :--- |
  | `tickets` | `integer` | Required, strict integer `>= 1` (rejects `bool`, floats, `0`, negatives). |

  ```json
  {
    "tickets": 2
  }
  ```

- **Success Response (`201 Created`)**: `BookingResponse` (`status = "confirmed"`, `unit_price` snapshotted from `event.ticket_price`, `total_price = unit_price * tickets`, `event.seats_available` atomically decremented by `tickets`).
  ```json
  {
    "id": 10,
    "user_id": 2,
    "event_id": 1,
    "tickets": 2,
    "unit_price": 75.5,
    "total_price": 151.0,
    "booked_at": "2026-12-12T08:30:00Z",
    "status": "confirmed",
    "cancelled_at": null,
    "user": {
      "id": 2,
      "email": "alice@example.com",
      "full_name": "Alice Smith"
    },
    "event": {
      "id": 1,
      "event_code": "EVT-2026-001",
      "name": "Winter Jazz Gala",
      "venue": "Symphony Hall",
      "category": "concert",
      "date_time": "2026-12-25T19:00:00Z",
      "ticket_price": 75.5
    }
  }
  ```

- **Error Responses**:
  | Status | `error_code` | Condition | Example `detail` |
  | :--- | :--- | :--- | :--- |
  | `400` | `EVENT_IN_PAST` | `event.date_time <= now_utc`. | `"Cannot book tickets for an event that has already started or passed."` |
  | `401` | `UNAUTHORIZED` | Missing, invalid, or expired Bearer token. | `"Authentication credentials were not provided or are invalid."` |
  | `404` | `EVENT_NOT_FOUND` | No event exists with `id`. | `"Event not found."` |
  | `409` | `INSUFFICIENT_SEATS` | `tickets > event.seats_available` (including `seats_available == 0`). | `"Not enough seats available for this booking."` |
  | `422` | `VALIDATION_ERROR` | Invalid `:id`, non-integer/`bool`/`< 1` `tickets`, missing `tickets`, extra fields. | `"Request validation failed."` |

---

### 3.9 `POST /api/events/:id/add-seats`

- **Auth / Role**: `Admin Only` (`role == "admin"`)
- **Path Parameters**: `id` (`integer >= 1`)
- **Query Parameters**: None
- **Request Body** (`extra="forbid"`):
  | Field | Type | Constraints |
  | :--- | :--- | :--- |
  | `seats` | `integer` | Required, strict integer `>= 1` (rejects `bool`, floats, `0`, negatives). |

  ```json
  {
    "seats": 50
  }
  ```

- **Success Response (`200 OK`)**: Updated `EventResponse` with `seats_available` atomically increased by `seats`.
- **Error Responses**:
  | Status | `error_code` | Condition | Example `detail` |
  | :--- | :--- | :--- | :--- |
  | `400` | `EVENT_IN_PAST` | `event.date_time <= now_utc`. | `"Cannot add seats to an event that has already started or passed."` |
  | `401` | `UNAUTHORIZED` | Missing, invalid, or expired Bearer token. | `"Authentication credentials were not provided or are invalid."` |
  | `403` | `ADMIN_REQUIRED` | Authenticated user has `role != "admin"`. | `"Admin privileges are required for this action."` |
  | `404` | `EVENT_NOT_FOUND` | No event exists with `id`. | `"Event not found."` |
  | `422` | `VALIDATION_ERROR` | Invalid `:id`, non-integer/`bool`/`< 1` `seats`, missing `seats`, extra fields. | `"Request validation failed."` |

---

### 3.10 `GET /api/bookings/me`

- **Auth / Role**: `Authenticated User` (`user` or `admin`)
- **Query Parameters**: None
- **Behavior**: Returns all bookings owned by `current_user.id` (`confirmed` and `cancelled`), sorted by `booked_at DESC, id DESC`.
- **Request Body**: None
- **Success Response (`200 OK`)**: Array of `BookingResponse` (`[]` if user has no bookings).
- **Error Responses**:
  | Status | `error_code` | Condition | Example `detail` |
  | :--- | :--- | :--- | :--- |
  | `401` | `UNAUTHORIZED` | Missing, invalid, or expired Bearer token. | `"Authentication credentials were not provided or are invalid."` |

---

### 3.11 `POST /api/bookings/:id/cancel`

- **Auth / Role**: `Authenticated User` (Booking Owner Only)
- **Path Parameters**: `id` (`integer >= 1`)
- **Query Parameters**: None
- **Request Body**: None
- **Success Response (`200 OK`)**: Updated `BookingResponse` with `status: "cancelled"`, non-null `cancelled_at`, and `tickets` atomically restored to `event.seats_available`.
  ```json
  {
    "id": 10,
    "user_id": 2,
    "event_id": 1,
    "tickets": 2,
    "unit_price": 75.5,
    "total_price": 151.0,
    "booked_at": "2026-12-12T08:30:00Z",
    "status": "cancelled",
    "cancelled_at": "2026-12-12T09:15:00Z",
    "user": {
      "id": 2,
      "email": "alice@example.com",
      "full_name": "Alice Smith"
    },
    "event": {
      "id": 1,
      "event_code": "EVT-2026-001",
      "name": "Winter Jazz Gala",
      "venue": "Symphony Hall",
      "category": "concert",
      "date_time": "2026-12-25T19:00:00Z",
      "ticket_price": 75.5
    }
  }
  ```

- **Error Responses** (evaluated in order):
  | Status | `error_code` | Condition | Example `detail` |
  | :--- | :--- | :--- | :--- |
  | `401` | `UNAUTHORIZED` | Missing, invalid, or expired Bearer token. | `"Authentication credentials were not provided or are invalid."` |
  | `404` | `BOOKING_NOT_FOUND` | No booking exists with `id`. | `"Booking not found."` |
  | `403` | `NOT_BOOKING_OWNER` | `booking.user_id != current_user.id` (even if user is `admin`). | `"You are not authorized to cancel this booking."` |
  | `409` | `BOOKING_ALREADY_CANCELLED` | `booking.status == "cancelled"`. | `"This booking has already been cancelled."` |
  | `400` | `CANCELLATION_WINDOW_CLOSED` | `now_utc >= event.date_time`. | `"Bookings cannot be cancelled after the event has started."` |
  | `422` | `VALIDATION_ERROR` | Invalid `:id` (`<= 0` or non-integer). | `"Request validation failed."` |
