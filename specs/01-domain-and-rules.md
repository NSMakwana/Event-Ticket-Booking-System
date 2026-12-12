# 01 — Domain Model, Business Rules & Backend Architecture

This document is the single source of truth for database entities, field constraints, domain invariants, concurrency guarantees, and backend SOLID layer boundaries for the **Event Ticket Booking System**.

---

## 1. System-Wide Value Conventions

| Concept | Rule |
| :--- | :--- |
| **Primary Keys** | Auto-increment positive integers (`int >= 1`). |
| **Timestamps** | All datetimes are timezone-aware UTC (`timezone.utc`). Naive datetimes (missing `Z` or offset) are rejected at API input. On SQLite, a SQLAlchemy `TypeDecorator` normalizes writes to UTC and hydrates reads with `tzinfo=timezone.utc`. |
| **Money / Prices** | Stored as `Numeric(10, 2)` (`>= 0.00`), computed using Python `decimal.Decimal` (`ROUND_HALF_UP` to `0.01`), serialized in JSON as a `number` rounded to 2 decimal places. |
| **Whole Numbers** | Ticket and seat counts (`tickets`, `seats`, `seats_available`) MUST be strict JSON integers (booleans `true`/`false`, floats like `1.5` or `2.0`, and non-numeric strings MUST be rejected). |
| **Reference Clock** | `now_utc = datetime.now(timezone.utc)`. An event is **upcoming** iff `event.date_time > now_utc`; `event.date_time <= now_utc` is **past/started**. |

---

## 2. Database Entities & Relationships

```mermaid
erDiagram
    USERS ||--o{ BOOKINGS : places
    EVENTS ||--o{ BOOKINGS : receives

    USERS {
        int id PK
        string email UK
        string full_name
        string hashed_password
        string role
        datetime created_at
    }

    EVENTS {
        int id PK
        string event_code UK
        string name
        string venue
        string category
        datetime date_time
        numeric ticket_price
        int seats_available
        datetime created_at
        datetime updated_at
    }

    BOOKINGS {
        int id PK
        int user_id FK
        int event_id FK
        int tickets
        numeric unit_price
        numeric total_price
        datetime booked_at
        string status
        datetime cancelled_at
    }
```

### 2.1 `User` (`users` table)

| Field | SQL Type | Python Type | Constraints & Defaults | Normalization / Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `int` | `PRIMARY KEY`, auto-increment | Unique surrogate identifier (`>= 1`). |
| `email` | `VARCHAR(255)` | `str` | `NOT NULL`, `UNIQUE`, indexed | Trimmed and lowercased (`strip().lower()`). Valid email format required. |
| `full_name` | `VARCHAR(120)` | `str` | `NOT NULL`, `CHECK (LENGTH(TRIM(full_name)) >= 1)` | Trimmed string, `1..120` chars. |
| `hashed_password` | `VARCHAR(255)` | `str` | `NOT NULL` | Salted password hash (bcrypt or argon2id). Never exposed in any API response. |
| `role` | `VARCHAR(16)` | `UserRole` (`str` enum) | `NOT NULL`, `DEFAULT 'user'`, `CHECK (role IN ('user', 'admin'))` | Public registration always assigns `'user'`. Admins are provisioned via DB seed/CLI/test fixtures. |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | `datetime` | `NOT NULL` | Set to `now_utc` on insert. |

### 2.2 `Event` (`events` table)

| Field | SQL Type | Python Type | Constraints & Defaults | Normalization / Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `int` | `PRIMARY KEY`, auto-increment | Unique surrogate identifier (`>= 1`). |
| `event_code` | `VARCHAR(50)` | `str` | `NOT NULL`, `UNIQUE`, case-insensitive unique index on `LOWER(event_code)` | Trimmed string (`1..50` chars). Preserves trimmed case on display; compared case-insensitively for uniqueness. |
| `name` | `VARCHAR(200)` | `str` | `NOT NULL`, `CHECK (LENGTH(TRIM(name)) >= 1)` | Trimmed string, `1..200` chars. |
| `venue` | `VARCHAR(200)` | `str` | `NOT NULL`, `CHECK (LENGTH(TRIM(venue)) >= 1)` | Trimmed string, `1..200` chars. |
| `category` | `VARCHAR(32)` | `EventCategory` (`str` enum) | `NOT NULL`, `CHECK (category IN ('concert', 'conference', 'sports', 'theatre'))` | Exact lowercase enum values: `concert`, `conference`, `sports`, `theatre`. |
| `date_time` | `TIMESTAMP WITH TIME ZONE` | `datetime` | `NOT NULL`, indexed | Stored in UTC. Must be strictly in the future on create/update. |
| `ticket_price` | `NUMERIC(10, 2)` | `Decimal` | `NOT NULL`, `CHECK (ticket_price >= 0)` | Allows `0.00` (free events) up to `99999999.99`, max 2 decimal places. |
| `seats_available` | `INTEGER` | `int` | `NOT NULL`, `CHECK (seats_available >= 0)` | Whole number `>= 0`. |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | `datetime` | `NOT NULL` | Set to `now_utc` on insert. |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | `datetime` | `NOT NULL` | Set to `now_utc` on insert and every update/seat mutation. |

### 2.3 `Booking` (`bookings` table)

| Field | SQL Type | Python Type | Constraints & Defaults | Normalization / Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `int` | `PRIMARY KEY`, auto-increment | Unique surrogate identifier (`>= 1`). |
| `user_id` | `INTEGER` | `int` | `NOT NULL`, `FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE RESTRICT`, indexed | Owner of the booking. |
| `event_id` | `INTEGER` | `int` | `NOT NULL`, `FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE RESTRICT`, indexed | Target event. Deletion of an event with bookings is blocked. |
| `tickets` | `INTEGER` | `int` | `NOT NULL`, `CHECK (tickets >= 1)` | Whole number `>= 1`. |
| `unit_price` | `NUMERIC(10, 2)` | `Decimal` | `NOT NULL`, `CHECK (unit_price >= 0)` | Immutable snapshot of `event.ticket_price` at booking time. |
| `total_price` | `NUMERIC(10, 2)` | `Decimal` | `NOT NULL`, `CHECK (total_price >= 0)` | `(unit_price * tickets)` quantized to `0.01`. Immutable after creation. |
| `booked_at` | `TIMESTAMP WITH TIME ZONE` | `datetime` | `NOT NULL` | Set to `now_utc` at creation. |
| `status` | `VARCHAR(16)` | `BookingStatus` (`str` enum) | `NOT NULL`, `DEFAULT 'confirmed'`, `CHECK (status IN ('confirmed', 'cancelled'))` | Lifecycle state: `confirmed` -> `cancelled` (terminal). |
| `cancelled_at` | `TIMESTAMP WITH TIME ZONE` | `datetime | None` | `NULLABLE` | `NULL` while `confirmed`; set to `now_utc` on cancellation. |

### 2.4 Relationships & Database Engine Guarantees

- **Cardinality**:
  - `User` `1 : N` `Booking` (`Booking.user_id -> User.id`).
  - `Event` `1 : N` `Booking` (`Booking.event_id -> Event.id`).
- **SQLite Foreign Key Activation**: On SQLite connections, the database layer MUST execute `PRAGMA foreign_keys=ON` on connect so `ON DELETE RESTRICT` constraints are enforced identically to PostgreSQL.
- **Case-Insensitive Uniqueness**: Enforce a functional unique index on `LOWER(event_code)` (and `LOWER(email)`) in addition to service-layer checks so concurrent inserts cannot violate case-insensitive uniqueness.

---

## 3. Business Invariants & Edge-Case Rules

| Rule ID | Rule Name | Exact Invariant & Enforcement | Failure HTTP / `error_code` |
| :--- | :--- | :--- | :--- |
| **BR-01** | **Unique Email & Default Role** | `email` is trimmed & lowercased. Duplicate `email` is rejected. Public registration always sets `role = "user"`; passing `role` in registration payload is forbidden (`extra="forbid"`). | `409` `DUPLICATE_EMAIL` / `422` `VALIDATION_ERROR` |
| **BR-02** | **Auth Credential Verification** | Login verifies `email` (case-insensitive) and `password` against `hashed_password`. Missing/invalid JWT, expired JWT, or unknown user returns `401`. | `401` `INVALID_CREDENTIALS` / `401` `UNAUTHORIZED` |
| **BR-03** | **Unique `event_code` (Create & Update)** | `event_code` (trimmed) must be case-insensitively unique across all events. On `POST /api/events`, any match fails. On `PUT /api/events/:id`, any match where `other.id != target.id` fails; keeping the event's own `event_code` (including case change) succeeds. | `409` `DUPLICATE_EVENT_CODE` |
| **BR-04** | **Event Temporal Bounds (Create & Update)** | On `POST /api/events`, `date_time` MUST be `> now_utc`. On `PUT /api/events/:id`, both the existing `event.date_time` (must not already be `<= now_utc`) and the new `date_time` MUST be `> now_utc`. | `400` `EVENT_IN_PAST` |
| **BR-05** | **Whole-Number Ticket & Seat Counts** | `tickets` (book) and `seats` (add-seats) MUST be strict integers `>= 1`. `seats_available` (create/update) MUST be strict integer `>= 0`. Booleans (`true`/`false`), decimals (`1.5`, `2.0`), strings, `0`, or negatives are rejected. | `422` `VALIDATION_ERROR` |
| **BR-06** | **No Booking Past Events** | `POST /api/events/:id/book` rejects any event with `event.date_time <= now_utc`, even if `seats_available > 0`. | `400` `EVENT_IN_PAST` |
| **BR-07** | **Seat Capacity Bound** | At booking time, `tickets <= event.seats_available` MUST hold. If `seats_available == 0` or `tickets > seats_available`, booking is rejected without modifying `seats_available`. | `409` `INSUFFICIENT_SEATS` |
| **BR-08** | **Price Snapshot Immutability** | Booking creation snapshots `unit_price = event.ticket_price` and stores `total_price = (unit_price * tickets).quantize(Decimal("0.01"))`. Subsequent `PUT /api/events/:id` price updates MUST NOT alter existing bookings. | N/A (invariant) |
| **BR-09** | **Add-Seats Rules** | Admin only. `seats` must be strict integer `>= 1`. Rejected if `event.date_time <= now_utc`. Atomically increments `seats_available += seats`. | `403` `ADMIN_REQUIRED` / `400` `EVENT_IN_PAST` / `422` `VALIDATION_ERROR` |
| **BR-10** | **Event Deletion Protection** | Admin only. `DELETE /api/events/:id` is rejected if **any** booking row (`confirmed` or `cancelled`) references `event_id`, preserving booking history and financial auditability. | `409` `EVENT_HAS_BOOKINGS` |
| **BR-11** | **Cancellation Ownership** | Only the booking owner (`booking.user_id == current_user.id`) may cancel via `POST /api/bookings/:id/cancel`. Even `admin` users receive `403` when attempting to cancel another user's booking. | `403` `NOT_BOOKING_OWNER` |
| **BR-12** | **Cancellation Timing** | Cancellation is permitted strictly before event start: `now_utc < event.date_time`. At or after `event.date_time`, cancellation is rejected and seats are untouched. | `400` `CANCELLATION_WINDOW_CLOSED` |
| **BR-13** | **Double-Cancel Guard** | A booking in `cancelled` status CANNOT be cancelled again. Second cancellation returns `409` and MUST NOT restore `tickets` to `seats_available` again. | `409` `BOOKING_ALREADY_CANCELLED` |
| **BR-14** | **Upcoming & Search Scope** | `GET /api/events` returns ONLY `date_time > now_utc`. `GET /api/events/search` defaults to `date_time > now_utc` when neither `start_date` nor `end_date` is provided; if `start_date` or `end_date` is supplied, the caller's explicit date window is honored (`start_date <= date_time <= end_date`). | `422` `VALIDATION_ERROR` (if `start_date > end_date` or `min_price > max_price`) |
| **BR-15** | **Role Access Boundaries** | Both `user` and `admin` roles are valid authenticated users and may book events (`POST /api/events/:id/book`), view their own bookings (`GET /api/bookings/me`), and cancel their own bookings (`POST /api/bookings/:id/cancel`). Only `admin` may create/update/delete events or add seats. | `403` `ADMIN_REQUIRED` |

### 3.1 Cancellation Evaluation Order

For `POST /api/bookings/:id/cancel`, checks MUST execute in this deterministic order:
1. Authenticate JWT (`401 UNAUTHORIZED` if missing/invalid/expired).
2. Load booking + joined event (`404 BOOKING_NOT_FOUND` if missing).
3. Verify ownership: `booking.user_id == current_user.id` (`403 NOT_BOOKING_OWNER` if mismatch).
4. Verify current status: `booking.status == "confirmed"` (`409 BOOKING_ALREADY_CANCELLED` if already `"cancelled"`).
5. Verify timing: `now_utc < event.date_time` (`400 CANCELLATION_WINDOW_CLOSED` if `now_utc >= event.date_time`).
6. Execute atomic DB transaction (status update + seat restoration).

### 3.2 Atomic Seat Updates & Concurrency Protocol

All seat-mutating operations (`book`, `cancel`, `add-seats`) MUST execute inside an explicit database transaction (`BEGIN ... COMMIT` / `ROLLBACK` on error) using conditional atomic SQL statements so overselling or double seat restoration cannot happen on either **SQLite** or **PostgreSQL**:

- **Book (`POST /api/events/:id/book`)**:
  1. Verify event exists (`404 EVENT_NOT_FOUND`) and `event.date_time > now_utc` (`400 EVENT_IN_PAST`).
  2. Snapshot `unit_price = event.ticket_price` (or reload inside txn) and execute conditional update:
     ```sql
     UPDATE events
     SET seats_available = seats_available - :tickets,
         updated_at = :now_utc
     WHERE id = :event_id
       AND date_time > :now_utc
       AND seats_available >= :tickets;
     ```
  3. Inspect affected `rowcount`:
     - If `rowcount == 0`: rollback; re-fetch event to distinguish `404` / `400 EVENT_IN_PAST` / `409 INSUFFICIENT_SEATS`.
     - If `rowcount == 1`: insert `Booking(status='confirmed', unit_price=..., total_price=...)` in the same transaction and commit.
- **Cancel (`POST /api/bookings/:id/cancel`)**:
  1. Perform ownership, status, and timing checks.
  2. Execute conditional state flip:
     ```sql
     UPDATE bookings
     SET status = 'cancelled',
         cancelled_at = :now_utc
     WHERE id = :booking_id
       AND status = 'confirmed';
     ```
  3. If `rowcount == 0` (concurrent cancel race): rollback and raise `409 BOOKING_ALREADY_CANCELLED`.
  4. If `rowcount == 1`: execute seat restoration in the same transaction and commit:
     ```sql
     UPDATE events
     SET seats_available = seats_available + :tickets,
         updated_at = :now_utc
     WHERE id = :event_id;
     ```
- **Add Seats (`POST /api/events/:id/add-seats`)**:
  1. Verify event exists (`404 EVENT_NOT_FOUND`) and `event.date_time > now_utc` (`400 EVENT_IN_PAST`).
  2. Atomically increment inside transaction:
     ```sql
     UPDATE events
     SET seats_available = seats_available + :seats,
         updated_at = :now_utc
     WHERE id = :event_id
       AND date_time > :now_utc;
     ```
  3. Commit and return updated `Event`.

---

## 4. Backend SOLID Architecture & Layer Boundaries

The backend follows strict **Clean / Layered SOLID Architecture** with inward-pointing dependencies:

```text
api/  --->  schemas/
  |
  +------>  services/  --->  repositories/ (Protocols/ABCs)
                                  ^
                                  | (implements)
                            repositories/sqlalchemy_*  --->  models/
```

### 4.1 Directory & Responsibility Contract

| Layer | Directory | Single Responsibility | Allowed Imports | Forbidden Imports |
| :--- | :--- | :--- | :--- | :--- |
| **Models** | `app/models/` | SQLAlchemy ORM table mappings, column types, DB `CheckConstraint`/`UniqueConstraint`/`Index`, relationships, and UTC `TypeDecorator`. | `sqlalchemy`, Python stdlib (`datetime`, `decimal`, `enum`). | `fastapi`, `pydantic`, `app.schemas`, `app.services`, `app.repositories`, `app.api`. |
| **Repositories** | `app/repositories/` | Abstract repository protocols (`UserRepositoryProtocol`, `EventRepositoryProtocol`, `BookingRepositoryProtocol`) + SQLAlchemy implementations, query building, conditional atomic SQL `UPDATE`s, DB integrity error capture. | `sqlalchemy`, `app.models`, domain exceptions/types. | `fastapi`, `pydantic`, `app.schemas`, `app.services`, `app.api`. |
| **Services** | `app/services/` | Business logic & transaction boundaries (`AuthService`, `EventService`, `BookingService`), password hashing/JWT issuance, invariant checks, raising typed `DomainError` exceptions. | `app.repositories` (protocols), `app.models` (types/enums), `app.core` (security/clock/errors), Python stdlib. | `fastapi` (`HTTPException`, `Request`, `Response`), `starlette`, raw HTTP status codes, `app.api`. |
| **Schemas** | `app/schemas/` | Pydantic v2 request/response DTOs, strict field validators (e.g., rejecting `bool` in `int` fields, enforcing UTC awareness, `extra="forbid"` on request DTOs), response serialization. | `pydantic`, `app.models` enums (or shared domain enums), stdlib. | `sqlalchemy`, `fastapi`, `app.repositories`, `app.services`, `app.api`. |
| **API (Controllers)** | `app/api/` | FastAPI routers, dependency wiring (`get_db`, `get_current_user`, `require_admin`), route ordering (`/events/search` before `/events/{event_id}`), calling services, mapping `DomainError` & `RequestValidationError` to HTTP status codes and JSON payloads. | `fastapi`, `app.schemas`, `app.services`, `app.core`. | Direct SQL/ORM queries (`Session.query`, `select(...)`), business rule branching. |

### 4.2 SOLID Principles Applied

- **Single Responsibility (SRP)**: Routers handle HTTP only; schemas handle DTO validation/serialization only; services orchestrate domain rules & transactions only; repositories handle SQL persistence only; models represent schema state only.
- **Open/Closed (OCP)**: Domain exceptions inherit from a base `DomainError(message, error_code, status_hint)` mapped centrally in a FastAPI exception handler; adding new domain rules does not require modifying router try/except boilerplate.
- **Liskov Substitution (LSP) & Interface Segregation (ISP)**: Separate focused repository interfaces (`UserRepository`, `EventRepository`, `BookingRepository`) allow substituting SQLAlchemy repositories with in-memory fakes in unit tests without breaking service behavior.
- **Dependency Inversion (DIP)**: Services depend on repository protocols/ABCs and an abstract clock/security provider rather than concrete FastAPI or engine globals, making unit testing deterministic (`now_utc` injection).
