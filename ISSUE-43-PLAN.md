# Issue #43: Refund preview on cancel: implementation plan

Source: GitHub issue #43 (body at [`issues/bodies/043-refund-preview.md`](issues/bodies/043-refund-preview.md), manifest entry in [`issues/manifest.json`](issues/manifest.json:236)). Labels: `size/M`, `area/fullstack`, `demo-pinned`.

## Top-Level Overview

**Goal.** Before a traveller confirms a cancellation, the cancel dialog shows what they get back: refund, fee and travel credit, with real cancellation-policy wording. Amounts are in credits (`formatCurrency` renders `1,000,000 cr`).

**Approach.** The backend owns the policy. A new read-only endpoint `GET /bookings/{booking_id}/cancellation-preview` returns the breakdown. The frontend only fetches and renders it. No payment processing, no schema change, no Java service change.

**Policy tiers.** Measured from now to flight departure, in 24-hour blocks:

| Time to departure | Refund | Fee | Travel credit | Not returned |
|---|---|---|---|---|
| 7 days or more | 100% | 0% | 0% | 0% |
| 3 to under 7 days | 75% | 10% | 15% | 0% |
| 1 to under 3 days | 0% | 25% | 75% (changed, see below) | 0% |
| Under 1 day, or already departed | 0% | 0% | 0% | 100% (total forfeit) |

**Decisions made with the user**
- The issue states the 1 to 2 day tier as 0% refund, 25% fee and 25% credit. That only accounts for 50% of the price. The user decided this is a mistake and the tier should sum to 100%. This plan uses **0% refund, 25% fee, 75% credit** as a working value. The user will confirm the final numbers on the issue. Keep the percentages as named constants in one place so a change is a one-line edit.
- The issue body in `issues/bodies/` is not edited by this plan. The issue is `demo-pinned`; the user owns that edit. If it is edited, use `python3 scripts/issues/sync_issues.py plan`, not GitHub directly (see [`issues/README.md`](issues/README.md)).
- Only the same-day tier is an intentional total forfeit. The response and the UI therefore carry a fourth "not returned" amount, so refund + fee + credit + not returned always equals the price paid.

**Assumptions to confirm during review**
- "Same-day" is interpreted as under 24 hours to departure, not a calendar-day comparison. This avoids a timezone question and matches the 24-hour blocks of the other tiers.
- A `booked` booking whose flight has already departed is treated as the total-forfeit tier.
- Naive departure strings (`YYYY-MM-DD HH:MM`) are treated as UTC, matching the seeded `Z` data.

**Stale artifact warning.** [`demos/dev_day_enablement_q3_2026/artifacts/02_implementation-plan-issue-43-refund-preview-on-cancel.md`](demos/dev_day_enablement_q3_2026/artifacts/02_implementation-plan-issue-43-refund-preview-on-cancel.md) describes different tiers (30 days, 8 to 30 days), a `$` display format, and a route-ordering concern. All three contradict the issue or the code. Do not use it as a source of truth, and do not edit it (the demo runbook pins it).

## Constraints found in the code

- **Two departure formats.** Test fixtures use `"2099-01-01 09:00"`. [`seed.py`](booking_system_backend/seed.py:40) stores `"2099-01-01T08:00:00Z"`. Python 3.11 (the Docker image, see [`Dockerfile`](booking_system_backend/Dockerfile)) `datetime.fromisoformat` accepts both. Local venv is Python 3.14.
- **All seeded flights depart in 2099**, so the running app only ever shows the full-refund tier. The service must accept an injectable "now" for tests.
- **Do not expose "now" on the REST route.** `FastApiMCP(app)` at [`server.py`](booking_system_backend/server.py:336) turns every route parameter into an MCP tool argument. "Now" is a service-function parameter only.
- **Route placement.** The new route goes above `FastApiMCP(app)`. It does not clash with `GET /bookings/{user_id}`, because the extra `/cancellation-preview` segment makes it a different path shape. No ordering trick is needed.
- **Service convention.** Service functions return `Model | ErrorResponse`; the endpoint maps `error_code` to an HTTP status, as in `cancel_booking_endpoint` ([`server.py`](booking_system_backend/server.py:175)).
- **Frontend error convention.** The axios interceptor in [`api.ts`](booking_system_frontend/src/services/api.ts:22) rejects with the response body. Do not rely on HTTP status.
- **No payment system.** Nothing in this change moves money or alters `price_paid` or booking status.

## Sub-Tasks

Do these in order, one at a time. Each is reviewable on its own.

### 1. Backend policy, schema and service function

- **Intent.** Put the cancellation policy in one tested place on the backend.
- **Expected Outcomes.**
  - A `CancellationPreview` response schema exists.
  - A service function returns the breakdown for a booking, or an `ErrorResponse`.
  - For every tier, refund + fee + credit + not returned equals `price_paid` exactly, with no rounding drift.
- **Todo List.**
  - [ ] Add a `CancellationPreview` Pydantic model to `schemas.py`. Fields: booking id, price paid, policy tier identifier, short tier label (for the badge), policy wording, refund amount, fee amount, credit amount, not-returned amount.
  - [ ] In `services/booking.py`, add the tier table as named constants (thresholds in hours or days, percentages per tier).
  - [ ] Add a helper that parses a departure string in both formats and returns a timezone-aware UTC datetime.
  - [ ] Add `get_cancellation_preview(db, booking_id, now=None)`. `now` defaults to the current UTC time. Errors: `BOOKING_NOT_FOUND`, `ALREADY_CANCELLED` (same codes and wording style as `cancel_booking`), `FLIGHT_NOT_FOUND` if the flight row is missing.
  - [ ] Compute fee and credit with integer arithmetic and give the remainder to the tier's dominant component, so the four amounts always sum to the price.
  - [ ] The function must be read-only: no commit, no seat or status change.
- **Relevant Context.**
  - [`booking_system_backend/services/booking.py`](booking_system_backend/services/booking.py:93): `cancel_booking` (place the new function below it); `SEAT_CLASS_MULTIPLIERS` shows the module's constant style.
  - [`booking_system_backend/schemas.py`](booking_system_backend/schemas.py:58): `BookingOut`, `ErrorResponse`.
  - [`booking_system_backend/models.py`](booking_system_backend/models.py): `Booking`, `Flight` (`departure_time` is a string column).
- **Status.** `[x] done`
- **Notes for the next sub-task.**
  - Tier ids are `full_refund`, `partial_refund`, `credit_only`, `non_refundable`. Tier thresholds are in `CANCELLATION_TIERS` and the two middle tiers' percentages in `_PARTIAL` and `_CREDIT_ONLY`.
  - `get_cancellation_preview(db, booking_id, now=None)` takes an aware UTC `now`. Pass `datetime(..., tzinfo=timezone.utc)` in tests.
  - The ORM columns are typed `Column[...]`, so the function uses `cast` to keep mypy from reporting new errors. The two mypy errors the hook reports in `services/flight.py` are not from this change; they are missing from `.bob/hooks/mypy-baseline.txt`.

### 2. Backend unit tests for the policy

- **Intent.** Prove each tier and both departure formats, as the issue requires.
- **Expected Outcomes.**
  - Tests cover all four tiers, both boundaries of each tier, both date formats, and the error cases.
  - At least one test uses the exact seed format (`"2099-01-01T08:00:00Z"`).
- **Todo List.**
  - [ ] Add a `TestCancellationPreview` class to `tests/test_services.py`, following the existing `TestCancelBooking` set-up (user, flight, booking built directly on `db_session`).
  - [ ] Inject `now` to land in each tier. Cover the boundary just below and exactly at 7 days, 3 days and 1 day, plus a departed flight.
  - [ ] Test the `"YYYY-MM-DD HH:MM"` format and the seed `...T...Z` format.
  - [ ] Assert the four amounts sum to `price_paid` in every tier, using a price that does not divide evenly.
  - [ ] Test not found and already cancelled return the right `error_code`.
  - [ ] Test that calling the preview leaves booking status and seat counts unchanged.
- **Relevant Context.**
  - [`booking_system_backend/tests/test_services.py`](booking_system_backend/tests/test_services.py:370): the existing cancel tests.
  - [`booking_system_backend/tests/conftest.py`](booking_system_backend/tests/conftest.py): in-memory DB via `db_session`; do not call `SessionLocal()` directly.
- **Status.** `[ ] pending`

### 3. Backend REST endpoint

- **Intent.** Expose the preview over REST (and, automatically, as an MCP tool).
- **Expected Outcomes.**
  - `GET /bookings/{booking_id}/cancellation-preview` returns the preview, 404 for an unknown booking or flight, 409 for an already cancelled booking.
  - The endpoint appears as an MCP tool with only `booking_id` as an argument.
- **Todo List.**
  - [ ] Import the new schema in `server.py` and add the route directly after `cancel_booking_endpoint`, above `FastApiMCP(app)`.
  - [ ] Map `BOOKING_NOT_FOUND` and `FLIGHT_NOT_FOUND` to 404 and everything else to 409, mirroring the cancel endpoint.
  - [ ] Write a docstring that reads well as an MCP tool description (the docstring becomes the tool description).
  - [ ] Add a short REST test class beside `TestCancelEndpoint` in `tests/test_rest.py`: success, 404, 409.
- **Relevant Context.**
  - [`booking_system_backend/server.py`](booking_system_backend/server.py:169): the bookings routes; `FastApiMCP(app)` at line 336.
  - [`booking_system_backend/tests/test_rest.py`](booking_system_backend/tests/test_rest.py:369): `TestCancelEndpoint`.
- **Status.** `[ ] pending`

### 4. Frontend types and API client

- **Intent.** Give the UI a typed way to fetch the preview.
- **Expected Outcomes.**
  - A `CancellationPreview` type mirrors the backend schema.
  - `getCancellationPreview(bookingId)` exists in `api.ts` and rejects with the error body on failure, like the other calls.
- **Todo List.**
  - [ ] Add the `CancellationPreview` interface to `src/types/index.ts`.
  - [ ] Add `getCancellationPreview` to `src/services/api.ts` next to `cancelBooking`.
- **Relevant Context.**
  - [`booking_system_frontend/src/types/index.ts`](booking_system_frontend/src/types/index.ts:20): `Booking`.
  - [`booking_system_frontend/src/services/api.ts`](booking_system_frontend/src/services/api.ts:137): `cancelBooking`.
- **Status.** `[ ] pending`

### 5. Frontend cancel dialog breakdown

- **Intent.** Replace the bare "are you sure?" text with the breakdown, in the style the issue's design notes ask for.
- **Expected Outcomes.**
  - Clicking "Cancel booking" opens the dialog straight away, with a loading state while the preview loads.
  - The loaded dialog shows, top to bottom: a tier badge (for example "Full refund" or "Non-refundable"), the policy wording, a segmented proportion bar, per-row icons for refund, fee and credit (plus the not-returned row when non-zero), a divider, and a "You'll receive back" row with the refund amount.
  - If the preview fails to load, the dialog shows a plain fallback message and the confirm button stays enabled, so the traveller can still cancel.
  - Confirming still calls the existing cancel flow unchanged.
  - Meaning is never conveyed by colour alone: every band has a text row, and the bar is decorative (`aria-hidden`).
- **Todo List.**
  - [ ] Add a small presentational component for the breakdown in `src/components/bookings/` so `MyBookings.tsx` stays readable. Props: the preview object only.
  - [ ] In `MyBookings.tsx`, add preview state (loading, loaded, failed). Fetch it when the cancel click handler runs.
  - [ ] Ignore a late response if the dialog was closed or a different booking was chosen in the meantime.
  - [ ] Clear preview state when the dialog closes or after a cancel completes.
  - [ ] Use `formatCurrency` for amounts and `lucide-react` icons (already a dependency). Use existing palette tokens and the space-themed styling in [`tailwind.config.js`](booking_system_frontend/tailwind.config.js), not standard Tailwind colour names.
  - [ ] Keep wording from the backend (`policy wording`, tier label); do not duplicate the policy text in the frontend.
- **Relevant Context.**
  - [`booking_system_frontend/src/pages/MyBookings.tsx`](booking_system_frontend/src/pages/MyBookings.tsx:91): `handleCancelClick`, `handleConfirmCancel`, and the modal at line 232.
  - [`booking_system_frontend/src/components/common/Modal.tsx`](booking_system_frontend/src/components/common/Modal.tsx), `Button`, `LoadingSpinner` in `components/common`.
  - [`booking_system_frontend/src/components/bookings/BookingCard.tsx`](booking_system_frontend/src/components/bookings/BookingCard.tsx): visual language (eyebrow labels, `panel`, mono numerals, status pill).
  - [`booking_system_frontend/src/utils/formatters.ts`](booking_system_frontend/src/utils/formatters.ts:39): `formatCurrency`.
- **Status.** `[ ] pending`

### 6. Verification

- **Intent.** Confirm the change works and nothing else broke.
- **Expected Outcomes.**
  - Backend and frontend checks pass with no new warnings.
  - Non-full-refund tiers have been seen at least once in the real UI or API, not only in unit tests.
- **Todo List.**
  - [ ] Run the `verify` skill at the default fast tier: backend pytest, frontend lint, frontend vitest.
  - [ ] Run `cd booking_system_backend && .venv/bin/python -m pytest` and ruff (config in [`ruff.toml`](booking_system_backend/ruff.toml)). The edit hooks also run mypy on backend `.py` files.
  - [ ] Run `cd booking_system_frontend && npm run lint && npm run build`.
  - [ ] Manual check: start the app, open My Bookings, cancel dialog shows the full-refund tier for a 2099 flight. For another tier, point a local booking's flight at a near-term `departure_time` in the gitignored `booking.db` (start with `SEED_DEMO_DATA=false` so it is not re-seeded), or call the endpoint directly.
  - [ ] No e2e run needed: no cross-service change. Docker is not reachable and Java is 25 in the current environment, so `./test.sh` and Maven against the hold service will not work here anyway.
- **Relevant Context.**
  - [`.bob/skills/verify/SKILL.md`](.bob/skills/verify/SKILL.md); verification commands also listed in the issue body.
- **Status.** `[ ] pending`

## Files expected to change

| File | Change |
|---|---|
| `booking_system_backend/schemas.py` | add `CancellationPreview` |
| `booking_system_backend/services/booking.py` | add policy constants, date parsing helper, `get_cancellation_preview` |
| `booking_system_backend/server.py` | add route above `FastApiMCP(app)` |
| `booking_system_backend/tests/test_services.py` | add `TestCancellationPreview` |
| `booking_system_backend/tests/test_rest.py` | add endpoint tests |
| `booking_system_frontend/src/types/index.ts` | add `CancellationPreview` |
| `booking_system_frontend/src/services/api.ts` | add `getCancellationPreview` |
| `booking_system_frontend/src/pages/MyBookings.tsx` | fetch preview, new dialog body |
| `booking_system_frontend/src/components/bookings/` (new file) | breakdown component |

The issue lists about six files; the REST test file and the new component are two additions beyond that list. No changes to `models.py`, `db.py`, `seed.py`, `conftest.py` or the Java service.

## Open items for the user

- Confirm the final percentages for the 1 to 2 day tier on the issue (plan assumes 0 / 25 / 75).
- Confirm "same-day" means under 24 hours to departure.
