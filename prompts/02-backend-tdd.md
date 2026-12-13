# Phase 2: Backend Strict TDD Cycle & Business Rule Audit (Prompts #4-#81)

> Raw verbatim user prompts exported chronologically from the project Antigravity development transcript (`Prompts #4-#81`).

## Prompt #4 (`2026-12-12T09:26:27Z`)

/plan Read `@specs/01-domain-and-rules.md` and `@specs/02-api-contract.md`.

Do NOT create or edit any files yet. Act as a TDD Architect and suggest a prioritized list of edge test cases we should write first, ordered from foundational (Security & Auth) to domain-critical (Events, Search, Bookings, Cancellation) as we are following strict TDD.

For each test case, list:
1. Target test file 
2. Exact test function name (`test_...`)
3. Specific edge condition and expected HTTP status / `error_code` from `@specs/02-api-contract.md`

Highlight the single best micro-test to write and commit first so we can follow a strict one-behavior-per-commit Red-Green-Refactor loop.

## Prompt #5 (`2026-12-12T09:34:02Z`)

In `backend/tests/integration/test_auth_api.py`, write ONLY Test #1 (`test_register_normalizes_email_assigns_user_role_and_omits_password`):
Do NOT write Tests #2–#7 yet, and do NOT modify any files inside `backend/app/`. Run `pytest` to confirm this test fails (Red).

## Prompt #6 (`2026-12-12T09:41:49Z`)

/plan can you explain me what is the use of conftest and fixture.Do not implement anything

## Prompt #7 (`2026-12-12T09:51:34Z`)

/plan to turn #1 test green implement the minimal features only to pass `test_register_normalizes_email_assigns_user_role_and_omits_password` pass.

do not implement anything else

## Prompt #8 (`2026-12-12T09:54:26Z`)

Comments on artifact URI: <artifact>

The user has approved this document.

## Prompt #9 (`2026-12-12T10:12:52Z`)

In `backend/tests/integration/test_auth_api.py`, append ONLY Test #2 (`test_register_rejects_role_mass_assignment_with_422`):
Do NOT modify any files inside `backend/app/` yet. Run `pytest` to confirm Test #2 fails (Red).

## Prompt #10 (`2026-12-12T11:17:03Z`)

yes but do not implement anything else only implement to turn test 2 green

## Prompt #11 (`2026-12-12T11:33:57Z`)

/plan CAN YOU GIVE ME THE LIST OF TEST CASES THAT YOU GAVE

## Prompt #12 (`2026-12-12T11:40:48Z`)

ok only write  test 3 do not implement anything

## Prompt #13 (`2026-12-12T11:48:22Z`)

yes only implement green pahse for Test 3

## Prompt #14 (`2026-12-12T11:58:32Z`)

now write test case 4 do not implement it

## Prompt #15 (`2026-12-12T12:10:11Z`)

implement green phase only for test4

## Prompt #16 (`2026-12-12T12:16:17Z`)

write the test case 5  do not implement it

## Prompt #17 (`2026-12-12T12:19:13Z`)

yes but only implement for test 5

## Prompt #18 (`2026-12-12T12:24:05Z`)

yes write test case 6 do not implement it

## Prompt #19 (`2026-12-12T12:27:17Z`)

yes only implement for test 6

## Prompt #20 (`2026-12-12T12:32:42Z`)

yes write test 7 do not implement it

## Prompt #21 (`2026-12-12T12:35:53Z`)

yes

## Prompt #22 (`2026-12-12T13:30:20Z`)

write test 8 do not implement it

## Prompt #23 (`2026-12-12T13:35:35Z`)

yes but only implement test 8

## Prompt #24 (`2026-12-12T13:41:20Z`)

write Test 9 do not implement it

## Prompt #25 (`2026-12-12T13:45:43Z`)

yes

## Prompt #26 (`2026-12-12T14:20:21Z`)

write test 10 do not implement it

## Prompt #27 (`2026-12-12T14:30:09Z`)

yes but only implement test 10

## Prompt #28 (`2026-12-12T14:42:35Z`)

yes write test 11 do not implement it

## Prompt #29 (`2026-12-12T14:45:54Z`)

tell me what this test is meant for

## Prompt #30 (`2026-12-12T14:49:54Z`)

implement test 11 only

## Prompt #31 (`2026-12-12T15:00:16Z`)

write test 12 do not implement it

## Prompt #32 (`2026-12-12T15:04:49Z`)

Implement test 12 only

## Prompt #33 (`2026-12-12T15:18:52Z`)

/plan before moving further generate unit tests if it is required now

## Prompt #34 (`2026-12-12T15:28:02Z`)

yes implement unit tests and run it if any of this fails then do not fix  anything let me review it.

## Prompt #35 (`2026-12-12T15:40:29Z`)

yes help me to debug and fix it

## Prompt #36 (`2026-12-12T15:51:34Z`)

yes write test 13

## Prompt #37 (`2026-12-12T15:59:21Z`)

yes implement only test 13

## Prompt #38 (`2026-12-12T16:02:25Z`)

yes write test 14 and if you want I can run it if dont want to run

## Prompt #39 (`2026-12-12T16:10:26Z`)

run @[Quote]

## Prompt #40 (`2026-12-12T16:12:27Z`)

implement test 14 only

## Prompt #41 (`2026-12-12T16:16:37Z`)

yes write test 15

## Prompt #42 (`2026-12-12T16:22:23Z`)

yes implement for test 15

## Prompt #43 (`2026-12-12T16:27:11Z`)

yes write test 16

## Prompt #44 (`2026-12-12T16:29:08Z`)

yes implement test 16

## Prompt #45 (`2026-12-12T16:38:58Z`)

write test 17 do not implement

## Prompt #46 (`2026-12-12T16:42:39Z`)

implement test 17

## Prompt #47 (`2026-12-12T16:45:45Z`)

write test 18

## Prompt #48 (`2026-12-12T16:47:59Z`)

Implement test 18

## Prompt #49 (`2026-12-12T16:53:04Z`)

yes write test 19 do not implement

## Prompt #50 (`2026-12-12T16:56:32Z`)

yes Implement test 19

## Prompt #51 (`2026-12-12T17:35:06Z`)

write test 20 do not implement it

## Prompt #52 (`2026-12-12T17:38:44Z`)

implement test 20

## Prompt #53 (`2026-12-12T17:43:23Z`)

yes write test 21 donot implement it

## Prompt #54 (`2026-12-12T17:46:51Z`)

implement test 21

## Prompt #55 (`2026-12-12T17:49:03Z`)

write test 22

## Prompt #56 (`2026-12-12T17:50:48Z`)

implement test 22

## Prompt #57 (`2026-12-12T17:53:25Z`)

write test 23

## Prompt #58 (`2026-12-12T17:55:46Z`)

Implement test 23

## Prompt #59 (`2026-12-12T17:58:14Z`)

write test 24

## Prompt #60 (`2026-12-12T18:01:43Z`)

implement test 24

## Prompt #61 (`2026-12-12T18:03:55Z`)

write test 25

## Prompt #62 (`2026-12-12T18:06:27Z`)

implemnt est 25

## Prompt #63 (`2026-12-12T18:07:33Z`)

write test 26

## Prompt #64 (`2026-12-12T18:09:59Z`)

implemen test 26

## Prompt #65 (`2026-12-13T02:56:55Z`)

wrie test 27 do not implement it

## Prompt #66 (`2026-12-13T03:05:39Z`)

IMplement test 27

## Prompt #67 (`2026-12-13T03:11:01Z`)

write test 28

## Prompt #68 (`2026-12-13T03:12:41Z`)

implemnt test 28

## Prompt #69 (`2026-12-13T03:18:08Z`)

write test 29

## Prompt #70 (`2026-12-13T03:19:43Z`)

IMplement test 29

## Prompt #71 (`2026-12-13T03:21:14Z`)

write test 30

## Prompt #72 (`2026-12-13T03:22:08Z`)

IMplement test 30

## Prompt #73 (`2026-12-13T03:23:09Z`)

write test 31

## Prompt #74 (`2026-12-13T03:24:41Z`)

IMplement test 31

## Prompt #75 (`2026-12-13T03:25:51Z`)

write test 32

## Prompt #76 (`2026-12-13T03:26:44Z`)

implement test 32

## Prompt #77 (`2026-12-13T03:29:39Z`)

write test 33

## Prompt #78 (`2026-12-13T03:31:10Z`)

IMplement test 33

## Prompt #79 (`2026-12-13T03:43:21Z`)

/plan Inspect `backend/tests/integration/test_events_api.py` and `backend/tests/integration/test_bookings_api.py` against these three edge cases:

1. **Re-Booking Restored Seats After Cancellation (`test_bookings_api.py`):**
   - Create an event with `total_seats=2`, book all 2 tickets (confirming `seats_available == 0` and a second booking fails with `409`), cancel the first booking (`POST /api/bookings/{id}/cancel`), and verify that a new user can subsequently book those 2 restored seats (`201 Created`).

2. **Historical Price Snapshot Stability After Admin Price Update (`test_bookings_api.py`):**
   - User books 2 tickets when `ticket_price` is `50.00` (`total_price == "100.00"`).
   - Admin updates the event via `PUT /api/events/{id}` changing `ticket_price` to `80.00`.
   - Assert `GET /api/bookings/me` still returns `total_price == "100.00"` for the existing booking.

3. **Upcoming-Only Filtering & Multi-Filter Search (`test_events_api.py`):**
   - Verify `GET /api/events` excludes events whose `date_time` has already passed (by advancing the injected clock or DB timestamp past start time) while still including sold-out upcoming events (`seats_available == 0`).
   - Verify `GET /api/events/search` accurately filters when combining multiple query parameters simultaneously (`q`/`name`/`venue`, `category`, `date_from`/`date_to`, and `min_price`/`max_price`).

**Instructions:**
- First check which of these assertions are already covered in `test_events_api.py` and `test_bookings_api.py` so we do not duplicate existing tests.
do not implemnt or write any test case

## Prompt #80 (`2026-12-13T03:47:39Z`)

Approved—proceed with the plan as written:
1. Place `test_list_upcoming_events_includes_sold_out_and_excludes_event_once_clock_passes_start` in `backend/tests/integration/test_events_search_api.py` to keep all `GET /api/events` tests together.
2. Extend Test #27 in `test_bookings_api.py` with the `GET /api/bookings/me` HTTP assertion (checking numeric `unit_price == 19.99`, `total_price == 59.97`, and `event.ticket_price == 99.99` per `02-api.md`), and add `test_rebooking_restored_seats_succeeds_for_new_user_after_cancellation`.
3. Skip adding any duplicate multi-filter search test since `test_search_combines_name_venue_category_date_and_price_filters_inclusively` already covers it.

Implement these additions now and run `pytest` to confirm everything passes.

## Prompt #81 (`2026-12-13T04:11:50Z`)

/plan do not implement any thing just check whether system follows these or not.Business rules:
• Unique event code: No two events may share an event code. Adding or updating an event with a
code that already exists must be rejected with a clear error.
• Ticket count: The number of tickets must be a whole number of at least 1 and must not exceed the
seats available. Invalid requests must be rejected with a clear error, and seats available must not
change.
• No past events: An event whose date and time have already passed cannot be booked.
• Booking record: Every successful booking must be stored with the user, the event, the number of
tickets, the total price (ticket price at the time of booking multiplied by the number of tickets), the
date and time of booking, and a status (confirmed or cancelled).
• Cancellation: Only the user who made a booking can cancel it, and only before the event starts.
Cancelling marks the booking as cancelled and returns its tickets to the seats available. A booking
cannot be cancelled twice.
