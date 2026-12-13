# Phase 1: Architecture Specifications & Project Scaffold (Prompts #1-#3)

> Raw verbatim user prompts exported chronologically from the project Antigravity development transcript (`Prompts #1-#3`).

## Prompt #1 (`2026-12-12T07:12:20Z`)

/plan Act as a Senior Software Architect. I am building a full-stack "Event Ticket Booking System" using a Python (FastAPI  + SQLite/PostgreSQL) backend and a React + Vite + Tailwind CSS frontend, following strict Spec-Driven Development (SDD) and Test-Driven Development (TDD).

Do NOT write any application code or test code yet. Your task is to generate unambiguous specification files inside a `specs/` directory at the root of the project, based strictly on the requirements below:

1. `specs/01-domain-and-rules.md`
   - Define the exact database entities (`User`, `Event`, `Booking`), their fields, data types, constraints, and relationships.
   - Define every business invariant and edge-case rule (unique `event_code` on create and update, whole-number ticket count >= 1 and <= `seats_available`, no booking past events, price snapshot on booking creation, cancellation ownership/timing/idempotency rules, and atomic seat updates).
   - Define the backend SOLID layer boundaries (`api/`, `schemas/`, `services/`, `repositories/`, `models/`).

2. `specs/02-api.md`
   - Document every required REST endpoint (`POST /api/auth/register`, `POST /api/auth/login`, `POST /api/events`, `GET /api/events`, `GET /api/events/search`, `PUT /api/events/:id`, `DELETE /api/events/:id`, `POST /api/events/:id/book`, `POST /api/events/:id/add-seats`, `GET /api/bookings/me`, `POST /api/bookings/:id/cancel`).
   - For each endpoint, specify: HTTP method, path, auth/role requirement (`Public`, `Authenticated User`, `Admin Only`), query parameters, exact JSON request body schema, exact JSON success response schema with HTTP status code, and every error HTTP status code (`400`, `401`, `403`, `404`, `409`, `422`) with clear error messages.

3. `specs/03-UI-behavior.md`
   - Define the frontend pages/views (Login/Register, Upcoming Events Dashboard with Search & Multi-Filter, My Bookings, and Admin Event Management).
   - Specify exact UI state rules (when "Book" is disabled, when "Cancel" is visible/enabled, role-based visibility for Admin actions, loading/empty/error states, and API field bindings matching `02-api.md`).

Requirements & Business Rules to encode:
- Auth: JWT token-based auth; roles `user` and `admin`.
- Event fields: unique `id`, unique `event_code`, `name`, `venue`, `category` (concert, conference, sports, theatre), `date_time` (timezone-aware UTC), `ticket_price`, `seats_available`.
- `GET /api/events`: lists upcoming events only.
- `GET /api/events/search`: filters by `name`, `venue`, `category`, date range, and price range.
- `POST /api/events/:id/book`: body `{ "tickets": 2 }`, validates whole number >= 1 and <= `seats_available`, rejects past events, decreases `seats_available`, stores booking with `user`, `event`, `tickets`, `total_price` (`ticket_price` at booking time * `tickets`), `booked_at`, and `status` (`confirmed` | `cancelled`).
- `POST /api/events/:id/add-seats`: Admin only, body `{ "seats": 50 }`.
- `POST /api/bookings/:id/cancel`: only booking owner, only before event start time, cannot cancel twice, sets status to `cancelled`, restores `tickets` to `seats_available`.

Make the specs deterministic, concise, and structured with Markdown tables and bullet points so they can serve as the single source of truth for pytest test generation.

## Prompt #2 (`2026-12-12T07:39:14Z`)

Comments on artifact URI: <artifact>

The user has approved this document.

## Prompt #3 (`2026-12-12T08:24:23Z`)

Act as a Senior Full-Stack Engineer. Read `@specs/01-domain-and-rules.md`, `@specs/02-api-contract.md`, and `@specs/03-ui-behavior.md` first so the project setup aligns 100% with our specifications.

Create ONLY the project directory structure, dependency configuration, database connection setup, empty/placeholder module files, Do NOT implement any business logic, auth endpoints, event endpoints, booking endpoints, or frontend feature components yet.

Generate the boiler plate for the following

1. Root Level:
   - `.gitignore` (ignoring `venv/`, `.venv/`, `__pycache__/`, `*.db`, `node_modules/`, `dist/`, `.env`)
   - `README.md` (with placeholder sections: Project Overview, Tech Stack, Local Setup Instructions, API Endpoints, Test Coverage Report, Screenshots, and `## My AI Usage`)
   - `prompts/` directory with a `.gitkeep` file

2. `backend/` (Python  / FastAPI / SQLite / Pytest)   

3. `frontend/` (React + Vite + Tailwind CSS)
 

Ensure clean SOLID separation, clear docstrings, and zero premature feature implementation.
