# Phase 4: Admin Seeding, INR Formatting & Final Submission Review (Prompts #92-#96)

> Raw verbatim user prompts exported chronologically from the project Antigravity development transcript (`Prompts #92-#96`).

## Prompt #92 (`2026-12-13T06:04:04Z`)

/plan is admin user created or have to seed it first

## Prompt #93 (`2026-12-13T06:05:52Z`)

do NOT implement `seed_admin` yet

Create `backend/tests/unit/test_seed_admin.py` using an in-memory SQLite session (or isolated repository) to test an idempotent `seed_admin` startup helper:
1. Creates an admin user (`role=UserRole.ADMIN`, normalized email, hashed password) when no user with `ADMIN_EMAIL` exists.
2. Does nothing (no duplicate error, no password overwrite, user count unchanged) when `seed_admin` is called a second time or when `ADMIN_EMAIL` already exists.
3. Skips seeding cleanly without crashing if `ADMIN_EMAIL` or `ADMIN_PASSWORD` is empty/unset.

## Prompt #94 (`2026-12-13T06:07:28Z`)

implement green phase

## Prompt #95 (`2026-12-13T06:35:17Z`)

Update the price formatting across `frontend/src/` (`EventsPage`, `EventCard`, `BookModal`, `MyBookingsPage`, `AdminPage`, and any shared currency formatter helper) from USD (`$`) to Indian Rupees (`₹`) using `new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", minimumFractionDigits: 2, maximumFractionDigits: 2 })`.

Update any currency symbol assertions in `frontend/src/**/*.test.jsx` to match `₹`, and run `npm test -- --run` to confirm all Vitest suites pass.

## Prompt #96 (`2026-12-13T06:45:08Z`)

Review the full repository (`backend/`, `frontend/`, `prompts/`, `README.md`) and update `README.md` so it is submission-ready:
1. Project Overview & Tech Stack: FastAPI, SQLAlchemy, SQLite, Pydantic v2, React (JSX), Vite, Tailwind CSS v3, Pytest, Vitest + React Testing Library.
2. **Local Setup & Run Instructions: Exact commands for backend (`venv`, `pip install -r requirements.txt`, `uvicorn app.main:app --reload`) and frontend (`npm install`, `npm run dev`), plus the default seeded Admin login credentials (`ADMIN_EMAIL` / `ADMIN_PASSWORD`) and Swagger UI URL (`http://127.0.0.1:8000/docs`).
3. Deployment Configuration: Explain `VITE_API_BASE_URL` for Vercel/Netlify (`vercel.json`, `public/_redirects`) and backend environment variables (`DATABASE_URL`, `SECRET_KEY`, `CORS_ORIGINS`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`).
4. Test Coverage Report:  Run `pytest --cov=app --cov-report=term-missing` in `backend/` and `npm test -- --run` in `frontend/`, and include the actual test counts and coverage summary in `README.md`.
5. `## My AI Usage` Section: Document which AI tools were used (Antigravity, GitHub Copilot, Gemini), how they supported TDD planning, test generation, and refactoring, and verify that raw prompt logs are organized cleanly in `prompts/`.
