# AI Prompt Logs

This directory stores chronological, verbatim user prompt logs captured during the Spec-Driven Development (SDD) and Test-Driven Development (TDD) lifecycle of the **Event Ticket Booking System**.

## Log Files

| File | Scope | Prompts |
| :--- | :--- | :--- |
| [01-architecture-and-scaffold.md](./01-architecture-and-scaffold.md) | SDD specification authoring (`specs/`) & initial repository scaffold | #1 – #3 |
| [02-backend-tdd.md](./02-backend-tdd.md) | Strict Red-Green-Refactor backend TDD (Tests #1–#33, unit tests, edge cases, rule audit) | #4 – #81 |
| [03-frontend-tdd.md](./03-frontend-tdd.md) | Frontend React/Vite/Tailwind/Vitest scaffold & Red-Green UI suites | #82 – #91 |
| [04-seeding-currency-and-review.md](./04-seeding-currency-and-review.md) | Idempotent `seed_admin` TDD, INR (`₹`) formatting, and submission review | #92 – #96 |

## Notes

- **Antigravity & Gemini**: Used for multi-file SDD specification design, architectural planning (`/plan`), strict one-test-at-a-time Red-Green-Refactor iterations, unit/integration/UI test generation, and refactoring reviews.
- **GitHub Copilot**: Used inline in the editor during local code review, small edits, and test assertions.
- File URIs pointing outside the workspace (`file:///...`) were normalized to `<artifact>` placeholders and personal OS user directory references scrubbed, leaving all user prompt text verbatim.
