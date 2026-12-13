# Event Ticket Booking System

A full-stack **Event Ticket Booking System** built with **Spec-Driven Development (SDD)** and strict **Test-Driven Development (TDD)** using a **FastAPI + SQLAlchemy + SQLite/PostgreSQL** backend and a **React (JSX) + Vite + Tailwind CSS v3** frontend.

---

## Live Deployment

- **Live Web App (Frontend):** https://event-ticket-booking-system-blond.vercel.app
- **Live API & Swagger Docs (Backend):** https://event-ticket-booking-system-9wa8.onrender.com/docs


## Project Overview

The system provides role-based ticket discovery, reservation, cancellation, and administrative event management backed by strict domain invariants:

- **Role-Based Access Control (`user` & `admin`)**: Salted `bcrypt` password hashing and stateless `HS256` JWT Bearer authentication (`POST /api/auth/register` always assigns `user`; initial `admin` accounts can be idempotently seeded on startup).
- **Upcoming Event Discovery & Multi-Filter Search**: Public browsing of upcoming events (`GET /api/events`) and combined filtering by `name`, `venue`, `category` (`concert`, `conference`, `sports`, `theatre`), UTC date range, and price range (`GET /api/events/search`).
- **Concurrency-Safe Atomic Booking & Cancellation**: SQLite connection hardening (`PRAGMA foreign_keys=ON`, `PRAGMA busy_timeout=30000`) with atomic conditional SQL updates prevent overselling and duplicate seat restoration under concurrent requests.
- **Immutable Monetary & Timezone Handling**: Ticket prices and booking totals (`unit_price`, `total_price`) are stored as `Numeric(10, 2)` using `Decimal` (`ROUND_HALF_UP`) so later admin price edits never alter historical bookings. All timestamps are stored and serialized as UTC ISO-8601 (`Z`) and formatted on the frontend in Indian Rupees (`₹`) via `Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" })`.
- **SOLID Layered Backend Architecture**: Clean separation across `api/` (routers, dependencies, exception handlers), `schemas/` (Pydantic v2 strict contracts), `services/` (business rules & injected clocks), `repositories/` (SQLAlchemy persistence), `models/` (ORM + `UTCDateTime`), and `core/` (config, database, security, domain exceptions).

### Specifications & Design Docs

- [Domain Model & Business Rules](specs/01-domain-and-rules.md)
- [REST API Contract](specs/02-api.md)
- [Frontend UI Behavior Specification](specs/03-UI-behavior.md)

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python 3.14, FastAPI, SQLAlchemy 2.0, Pydantic v2, `pydantic-settings`, SQLite (PostgreSQL-ready), `pyjwt`, `bcrypt`, Uvicorn |
| **Frontend** | React 18 (plain `.js`/`.jsx`), Vite 6, Tailwind CSS v3, React Router v6, `lucide-react` |
| **Testing & QA** | Pytest, `pytest-cov`, HTTPX (`TestClient`), Vitest, React Testing Library, `@testing-library/user-event`, `@testing-library/jest-dom`, `jsdom` |

---

## Repository Structure

```text
Event-Ticket-Booking-System/
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI routers (/api/auth, /api/events, /api/bookings), DI, exception handlers
│   │   ├── core/           # Settings, SQLAlchemy engine/PRAGMA setup, security (bcrypt/JWT), DomainError types
│   │   ├── models/         # User, Event, Booking ORM models & UTCDateTime TypeDecorator
│   │   ├── repositories/   # Repository interfaces & atomic SQLAlchemy implementations
│   │   ├── schemas/        # Strict Pydantic v2 request/response schemas (extra="forbid")
│   │   ├── services/       # AuthService, EventService, BookingService business logic
│   │   ├── main.py         # FastAPI factory & lifespan DB init + admin seed hook
│   │   └── seed.py         # Idempotent seed_admin helper (startup & python -m app.seed)
│   ├── tests/
│   │   ├── integration/    # 101 API integration & concurrency tests
│   │   └── unit/           # 90 isolated service, schema, security, type, config, & seed unit tests
│   ├── .env.example
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/
│   ├── public/_redirects   # Netlify SPA fallback rule
│   ├── src/
│   │   ├── api/            # Deployment-ready fetch wrapper (API_BASE_URL, JWT headers, error normalization)
│   │   ├── components/     # Navbar, EventCard, EventFilters, BookModal, AdminEventModal
│   │   ├── context/        # AuthContext & localStorage session management
│   │   ├── pages/          # EventsDashboardPage, LoginPage, RegisterPage, MyBookingsPage, AdminEventsPage + tests
│   │   ├── routes/         # ProtectedRoute & AdminRoute guards
│   │   ├── test/           # Vitest setup (@testing-library/jest-dom)
│   │   └── utils/          # INR currency & date/time formatters, form error helpers
│   ├── .env.example
│   ├── package.json
│   ├── vercel.json         # Vercel SPA rewrite configuration
│   └── vite.config.js      # /api proxy to 127.0.0.1:8000 & Vitest jsdom config
├── prompts/                # Raw chronological AI prompt logs organized by TDD phase
├── specs/                  # SDD single-source-of-truth domain, API, and UI specifications
└── README.md
```

---

## Local Setup & Run Instructions

### 1. Backend (`backend/`)

#### Windows (PowerShell)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

#### macOS / Linux (Bash)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

#### Configure Admin Seeding & Start the API Server

`backend/.env.example` leaves `ADMIN_EMAIL` and `ADMIN_PASSWORD` blank by default (which safely skips auto-seeding). To seed an initial Admin user on startup, set your desired credentials in `backend/.env` before starting Uvicorn:

```env
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=your-secure-admin-password
ADMIN_FULL_NAME=System Admin
```

You can also run the idempotent seeder explicitly at any time:

```bash
python -m app.seed
```

Start the FastAPI development server from `backend/`:

```bash
uvicorn app.main:app --reload
```

- **Backend API Base**: `http://127.0.0.1:8000/api`
- **Interactive Swagger UI**: [`http://127.0.0.1:8000/docs`](http://127.0.0.1:8000/docs)
- **ReDoc Documentation**: [`http://127.0.0.1:8000/redoc`](http://127.0.0.1:8000/redoc)

### 2. Frontend (`frontend/`)

In a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

- **Frontend App URL**: [`http://localhost:5173`](http://localhost:5173)
- During local development (`npm run dev`), `VITE_API_BASE_URL` can remain unset: [vite.config.js](frontend/vite.config.js) automatically proxies `/api/*` requests to `http://127.0.0.1:8000`.

---

## API Endpoints

Full request/response schemas and standardized error codes (`400`, `401`, `403`, `404`, `409`, `422`) are defined in [specs/02-api.md](specs/02-api.md) and live in Swagger UI at `http://127.0.0.1:8000/docs`.

| Method & Path | Access | Description | Success |
| :--- | :--- | :--- | :--- |
| `POST /api/auth/register` | Public | Register a standard `user` account | `201 Created` |
| `POST /api/auth/login` | Public | Authenticate credentials and issue HS256 JWT | `200 OK` |
| `GET /api/events` | Public | List upcoming events ordered ascending by `date_time` | `200 OK` |
| `GET /api/events/search` | Public | Filter events (`name`, `venue`, `category`, `start_date`, `end_date`, `min_price`, `max_price`) | `200 OK` |
| `POST /api/events` | Admin | Create a new upcoming event with unique `event_code` | `201 Created` |
| `PUT /api/events/{id}` | Admin | Update an upcoming event | `200 OK` |
| `DELETE /api/events/{id}` | Admin | Delete an event if it has zero bookings | `200 OK` |
| `POST /api/events/{id}/add-seats` | Admin | Atomically add seats (`{ "seats": N }`) to an upcoming event | `200 OK` |
| `POST /api/events/{id}/book` | Authenticated | Book whole-number tickets (`{ "tickets": N }`) and snapshot price | `201 Created` |
| `GET /api/bookings/me` | Authenticated | List current user's bookings newest first | `200 OK` |
| `POST /api/bookings/{id}/cancel` | Owner | Cancel booking before event starts and atomically restore seats | `200 OK` |

---

## Deployment Configuration

### Frontend (Vercely)

The frontend builds with Vite (`npm run build` outputting `frontend/dist/`) and ships SPA fallback rules so client-side routes (`/login`, `/register`, `/my-bookings`, `/admin`) work on direct navigation and page refreshes:

- **Vercel**: [frontend/vercel.json](frontend/vercel.json) rewrites `/(.*)` to `/index.html`.

- **Environment Variable (`VITE_API_BASE_URL`)**:
  - Set `VITE_API_BASE_URL` in your Vercel/Netlify project settings to your deployed backend URL **including `/api`** (for example, `https://your-api-domain.com/api`, see [frontend/.env.example](frontend/.env.example)).
  - 
  - In [frontend/src/api/client.js](frontend/src/api/client.js), `API_BASE_URL` defaults to `"/api"` when unset (for local Vite proxy) and trims any trailing slash in production.

### Backend (`backend/`)

Configure the following environment variables in your hosting environment (defined in [backend/app/core/config.py](backend/app/core/config.py) and [backend/.env.example](backend/.env.example)):

| Variable | Default (Dev) | Purpose |
| :--- | :--- | :--- |
| `DATABASE_URL` | `sqlite:///./event_booking.db` | SQLAlchemy connection string (includes `psycopg[binary]>=3.2.0` in `requirements.txt`, normalizes `postgres://` to `postgresql://`, and sets `pool_pre_ping=True` for PostgreSQL). |
| `JWT_SECRET_KEY` | `dev-secret-change-me` | HMAC-SHA256 signing key for JWT access tokens (set to a strong random secret in production). |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Access token lifetime in minutes. |
| `CORS_ORIGINS` | `["http://localhost:5173"]` | Comma-separated origins (e.g., `https://your-app.vercel.app,http://localhost:5173`) or JSON array of allowed frontend origins (whitespace & trailing slashes stripped). |
| `ADMIN_EMAIL` | `""` (empty) | Optional initial admin login email; skipped cleanly when blank. |
| `ADMIN_PASSWORD` | `""` (empty) | Optional initial admin password hashed with `bcrypt` on startup seed. |
| `ADMIN_FULL_NAME` | `"System Admin"` | Display name assigned if an initial admin account is seeded. |
| `APP_NAME` | `"Event Ticket Booking System"` | FastAPI OpenAPI / Swagger title. |

---

## Test Coverage Report

### Backend Suite (`pytest --cov=app --cov-report=term-missing` in `backend/`)

- **Result**: **`191 passed`** (`101` integration tests across 6 files + `90` unit tests across 6 files) in `41.30s` (`0 failed`, `0 skipped`, `1` upstream Starlette/HTTPX deprecation warning).
- **Total Statement Coverage**: **`95%`** (`842` statements, `44` missed).

| Module | Stmts | Miss | Cover |
| :--- | ---: | ---: | ---: |
| `app/__init__.py` | 0 | 0 | 100% |
| `app/api/__init__.py` | 0 | 0 | 100% |
| `app/api/dependencies.py` | 41 | 2 | 95% |
| `app/api/exception_handlers.py` | 12 | 0 | 100% |
| `app/api/router.py` | 6 | 0 | 100% |
| `app/api/routes/__init__.py` | 0 | 0 | 100% |
| `app/api/routes/auth.py` | 13 | 0 | 100% |
| `app/api/routes/bookings.py` | 14 | 0 | 100% |
| `app/api/routes/events.py` | 40 | 0 | 100% |
| `app/core/__init__.py` | 0 | 0 | 100% |
| `app/core/config.py` | 48 | 6 | 88% |
| `app/core/database.py` | 34 | 5 | 85% |
| `app/core/exceptions.py` | 21 | 0 | 100% |
| `app/core/security.py` | 26 | 0 | 100% |
| `app/main.py` | 24 | 2 | 92% |
| `app/models/__init__.py` | 4 | 0 | 100% |
| `app/models/booking.py` | 22 | 0 | 100% |
| `app/models/event.py` | 20 | 0 | 100% |
| `app/models/types.py` | 31 | 0 | 100% |
| `app/models/user.py` | 15 | 0 | 100% |
| `app/repositories/__init__.py` | 0 | 0 | 100% |
| `app/repositories/base.py` | 26 | 0 | 100% |
| `app/repositories/booking_repository.py` | 54 | 8 | 85% |
| `app/repositories/event_repository.py` | 70 | 6 | 91% |
| `app/repositories/user_repository.py` | 25 | 3 | 88% |
| `app/schemas/__init__.py` | 0 | 0 | 100% |
| `app/schemas/auth.py` | 24 | 0 | 100% |
| `app/schemas/booking.py` | 10 | 0 | 100% |
| `app/schemas/common.py` | 39 | 3 | 92% |
| `app/schemas/event.py` | 31 | 0 | 100% |
| `app/seed.py` | 35 | 8 | 77% |
| `app/services/__init__.py` | 0 | 0 | 100% |
| `app/services/auth_service.py` | 29 | 0 | 100% |
| `app/services/booking_service.py` | 53 | 1 | 98% |
| `app/services/event_service.py` | 75 | 0 | 100% |
| **TOTAL** | **842** | **44** | **95%** |

### Frontend Suite (`npm test -- --run` in `frontend/`)

- **Result**: **`5 test files passed (5)`**, **`31 tests passed (31)`** in `26.23s`.

| Test File | Tests Passed | Scope Covered |
| :--- | ---: | :--- |
| [src/App.test.jsx](frontend/src/App.test.jsx) | 1 | Root application router & shell smoke test |
| [src/pages/AuthPages.test.jsx](frontend/src/pages/AuthPages.test.jsx) | 7 | Registration (`409` handling), Login (`401` handling), JWT storage, role-aware Navbar |
| [src/pages/EventsPage.test.jsx](frontend/src/pages/EventsPage.test.jsx) | 7 | Upcoming event cards, INR price display, disabled `"Book"` state rules, search/reset |
| [src/pages/BookingFlow.test.jsx](frontend/src/pages/BookingFlow.test.jsx) | 6 | `BookModal` live total/validation/`409` errors, `/my-bookings`, conditional `"Cancel"` rules |
| [src/pages/AdminPage.test.jsx](frontend/src/pages/AdminPage.test.jsx) | 10 | `/admin` RBAC guard, Create/Edit/Delete event flows, `Add Seats`, domain error alerts |

### Frontend Production Build (`npm run build` in `frontend/`)

- **Result**: `vite build` transformed `1600 modules` and emitted `dist/index.html`, CSS, and JS bundles cleanly in `7.49s`.

---
## Screenshots

### Upcoming Events & Search Filter
![User Events Dashboard](docs/screenshots/User%20-%20Events.png)

### Searching & Filtering
![Search & Filter](docs/screenshots/Search%20by%20Category.png)


### Book an Event
![My Bookings Page](docs/screenshots/Booking%20an%20event.png)

### Cancelled an Event
![My Bookings Page](docs/screenshots/Cancelled%20booking.png)

### Admin Event Management 
![Admin Event Management](docs/screenshots/Admin%20-%20Create%20Event%20Form.png)

### Admin Create Event Form 
![Admin Create Event Form](docs/screenshots/Admin%20-%20Create%20Event%20Form.png)

### Admin Delete Event 
![Admin Delete booked Event](docs/screenshots/Deleting%20the%20booked%20Event.png)


---

## My AI Usage

### AI Tools Used

- **Antigravity**: Primary agentic engineering assistant used to execute structured Spec-Driven Development (`specs/`) and incremental one-test-at-a-time Red-Green-Refactor workflows across both backend and frontend.
- **Gemini**: Used alongside Antigravity `/plan` mode to analyze architectural tradeoffs, formalize domain invariants (atomic SQLite seat decrements/restorations, `Decimal` pricing, UTC datetime normalization, JWT claim structure), prioritize edge-case test matrices, and audit final business-rule compliance.
- **GitHub Copilot**: Used inline in the IDE during manual code inspection, micro-edits, and test assertion refinement.

### How AI Supported SDD & TDD Workflows

1. **Specification Planning (`specs/`)**: Drafted and reviewed deterministic domain rules, HTTP status/error contracts (`error_code`), and UI state matrices before writing implementation code.
2. **Strict Red-Green-Refactor Loop**: Generated failing tests first (`Tests #1–#33` in Pytest integration suites plus isolated service/schema/seeding unit tests and Vitest + Testing Library UI specs), reviewed each Red test before authorizing minimal Green code, and extracted shared helpers cleanly (schema validators, exception handlers, `formatters.js`, `EventCard`, `AdminEventModal`).
3. **Verification & Refactoring**: Audited all business rules, caught test-isolation gaps during final submission review (isolating `test_seed_admin.py` from local `.env` overrides and tightening Testing Library selectors in `EventsPage.test.jsx` / `AdminPage.test.jsx`), refactored currency formatting centrally to INR (`₹`), and regenerated verified coverage metrics.

### Prompt Logs (`prompts/`)

All raw prompt logs from the development workflow are organized chronologically inside [`prompts/`](prompts/README.md):

- [prompts/01-architecture-and-scaffold.md](prompts/01-architecture-and-scaffold.md) — SDD specification design & repository scaffolding (`Prompts #1–#3`)
- [prompts/02-backend-tdd.md](prompts/02-backend-tdd.md) — Backend TDD Red-Green-Refactor iterations, unit tests, edge cases, and business-rule audit (`Prompts #4–#81`)
- [prompts/03-frontend-tdd.md](prompts/03-frontend-tdd.md) — React (JSX), Tailwind CSS v3, & Vitest TDD implementation (`Prompts #82–#91`)
- [prompts/04-seeding-currency-and-review.md](prompts/04-seeding-currency-and-review.md) — Admin seeding TDD, INR currency update, and final submission review (`Prompts #92–#96`)
