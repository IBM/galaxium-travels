# Unified Seat Class Pricing Plan

Tracks issue #151 ([`issues/bodies/151-unified-pricing.md`](issues/bodies/151-unified-pricing.md)).

## Top-Level Overview

**Goal:** a seat has one price on the flight board, in the quote and on the booking, for all three classes: `economy`, `business`, `galaxium`.

**Finding:** the three classes already exist in the Python backend and the frontend.
- Python: `base_price` × 1.0 / 2.5 / 5.0, with a separate seat counter per class.
- Frontend: class picker and per-class prices.

The gap is the Java hold service and the Java→Python contract:
- `PricingService.calculatePrice()` uses its own price table and a `flightId % 3` multiplier. It ignores the flight's `base_price`.
- Java calls the top class `first`, so a `galaxium` quote falls back to the economy price.
- `HoldService.confirmHold()` does not send the quoted price. Python recomputes it, so `price_paid` can differ from the quote.

**Decisions (confirmed with the user):**
- Keep separate seat counters per class. There is no schema change and no data migration.
- Python is the only place that knows multipliers. Java asks Python for the price via `GET /flights/{flight_id}` and reads `economy_price`, `business_price` or `galaxium_price`.
- An unknown class or unknown flight is rejected at quote time.
- `confirmHold` sends `quoteId` and the quoted price. Python's `/internal/bookings/from-hold` stores it in `Booking.price_paid`. If the price is absent, Python falls back to computing it, so older callers still work.
- Quantity stays 1 per booking, and `price_paid` is the per-seat price (see #28 for group booking).
- Out of scope: dynamic pricing, discounts, currencies, frontend redesign, the seat map (#30).

**Prerequisite:** #149 (`GET /flights/{flight_id}`, PR #150) must be merged first. It is not in the code yet. Sub-task 1 checks this before any work starts.

**Verification:** use the `verify` skill. Cheap checks per sub-task:
- backend: `pytest`
- Java: `mvn test`

The e2e suite runs at the end, because the Python–Java contract changes (`./test.sh`).

## Sub-Tasks

### 1. Confirm the prerequisite and the price contract
**Status:** [ ] pending

- **Intent:** make sure Java can look up a flight's class price from Python before changing Java.
- **Expected Outcomes:**
  - `GET /flights/{flight_id}` exists on `main` and returns `FlightOut`, with `economy_price`, `business_price` and `galaxium_price`.
  - An unknown id returns 404 with `error_code` `FLIGHT_NOT_FOUND`. The 404 body sits under `detail`, as in `GET /user`.
- **Todo List:**
  1. Check whether #149 / PR #150 is merged. If not, stop and tell the user.
  2. Read the new handler and its error body shape. Java needs this to tell "flight not found" from "Python down".
  3. Record the response shape in this file under "Notes for next sub-task".
- **Relevant Context:**
  - [`server.py`](booking_system_backend/server.py), `GET /flights`
  - [`services/flight.py`](booking_system_backend/services/flight.py:10), `_flight_to_out`
  - [`issues/bodies/151-unified-pricing.md`](issues/bodies/151-unified-pricing.md), "Depends on"

### 2. Python: accept and store the quoted price on booking from a hold
**Status:** [ ] pending

- **Intent:** honour the quoted price (scope item 4) without changing the normal `/book` flow.
- **Expected Outcomes:**
  - `/internal/bookings/from-hold` reads an optional quoted price (and `quoteId`) from the payload and stores that price in `Booking.price_paid`.
  - Without a quoted price, behaviour is unchanged (computed price).
  - `POST /book` is unchanged.
  - The new MCP tool surface does not change in a way that breaks tests. The handler stays above `FastApiMCP(app)`.
- **Todo List:**
  1. Add an optional price override parameter to `book_flight()`. Keep the `BookingOut | ErrorResponse` return type and the `user_id` + `name` validation.
  2. Read the optional keys from `hold_data` in `create_booking_from_hold`. Use `.get()`, because the payload is a plain `dict`.
  3. Decide the key names with the Java side (camelCase, like `travelerId`): `quoteId` and `pricePerSeat`. Record them in this file.
  4. Add tests in `test_services.py` and `test_rest.py`: with price (stored), without price (computed), and the existing seat and name checks.
- **Relevant Context:**
  - [`services/booking.py`](booking_system_backend/services/booking.py:16), `book_flight`, `SEAT_CLASS_MULTIPLIERS`
  - [`server.py`](booking_system_backend/server.py:221), `create_booking_from_hold`
  - [`tests/conftest.py`](booking_system_backend/tests/conftest.py): DB isolation via `dependency_overrides`
  - Footgun: service functions return Union types and do not raise.

### 3. Java: price quotes from Python and reject unknown classes
**Status:** [ ] pending

- **Intent:** remove the split-brain price (scope items 1 and 2).
- **Expected Outcomes:**
  - `PricingService` no longer has its own price table or `flightId % 3` logic.
  - It gets the class price from Python via `GET /flights/{flightId}` and returns the matching price.
  - `galaxium` works, `first` is gone, and the class name is matched case-insensitively against `economy|business|galaxium`.
  - An unknown class is rejected. An unknown flight is rejected. A Python outage gives a clear error.
  - The Python proxy `POST /quotes` returns these failures as `{"error": ...}` (it already does for HTTP errors).
- **Todo List:**
  1. Add a "get flight prices" method to `PythonBackendClient`, reusing its `HttpClient`, `python.backend.url` and `ObjectMapper`. Parse only the price fields.
  2. Rewrite `PricingService.calculatePrice()` to use that call. Throw `IllegalArgumentException` for an invalid class or unknown flight, so the error type matches how the services signal "not found".
  3. Check how `QuoteController.createQuote` surfaces a thrown exception. Today it has no handler and would give a 500. Add a minimal mapping to 400 (or 404 for an unknown flight), so the proxy can show a meaningful message.
  4. `QuoteService.createQuote` keeps computing `totalPrice = pricePerSeat * quantity`. Quote entity fields do not change.
  5. Add unit tests: `PricingServiceTest` (all three classes, the 5.0× galaxium case, unknown class, unknown flight, Python error). Extend `PythonBackendClientTest` and `QuoteControllerTest`.
- **Relevant Context:**
  - [`PricingService.java`](booking_system_inventory_hold_service/src/main/java/com/galaxium/holdservice/service/PricingService.java)
  - [`QuoteService.java`](booking_system_inventory_hold_service/src/main/java/com/galaxium/holdservice/service/QuoteService.java:28)
  - [`QuoteController.java`](booking_system_inventory_hold_service/src/main/java/com/galaxium/holdservice/api/QuoteController.java:22)
  - [`PythonBackendClient.java`](booking_system_inventory_hold_service/src/main/java/com/galaxium/holdservice/client/PythonBackendClient.java)
  - `application.properties`: `python.backend.url`
  - Lombok `@RequiredArgsConstructor` and `@Transactional` conventions. Java 17 or 21 is required.
  - Existing tests: `PythonBackendClientTest`, `QuoteControllerTest`, `CreateQuoteRequestTest`. None cover pricing today.

### 4. Java: lock the quoted price when confirming a hold
**Status:** [ ] pending

- **Intent:** send the quote's price to Python at confirmation (scope item 3).
- **Expected Outcomes:**
  - The payload built in `HoldService.confirmHold()` includes `quoteId` and `pricePerSeat` (names as decided in sub-task 2).
  - Idempotent confirm and the failure path (`CONFIRMATION_FAILED`) behave as before.
- **Todo List:**
  1. Add the two fields to the `holdData` map in `confirmHold`.
  2. Update or add unit tests for the payload. Check how `HoldServiceApplicationTests` and `PythonBackendClientTest` build it.
  3. If `BookingResponse` should expose `price_paid`, add the field (optional, useful for the e2e assertion). Python already returns it in `BookingOut`.
- **Relevant Context:**
  - [`HoldService.java`](booking_system_inventory_hold_service/src/main/java/com/galaxium/holdservice/service/HoldService.java:75)
  - [`PythonBackendClient.java`](booking_system_inventory_hold_service/src/main/java/com/galaxium/holdservice/client/PythonBackendClient.java:60), `BookingResponse`

### 5. End-to-end assertions and frontend check
**Status:** [ ] pending

- **Intent:** prove the acceptance criteria across services.
- **Expected Outcomes:**
  - e2e asserts that the quote price equals the flight board price for each class, including `galaxium`.
  - e2e asserts that the confirmed booking's `price_paid` equals the quote price.
  - e2e asserts that an unknown class is rejected.
  - The frontend shows the quote error from `createQuote()` instead of failing silently (HTTP 200 with an `error` body, per the proxy footgun). Only fix this if it is actually broken. Do not redesign.
- **Todo List:**
  1. In `e2e/test_holds.py`, add price assertions to the confirm test. Add a galaxium quote test and an unknown-class test. Use `helpers.py` (`create_quote`, `find_flight_with_seats`).
  2. Read `BookingModal.handleGetQuote` to see how an `error` body is handled. Adjust only if needed.
  3. Run the full verification: `pytest`, `mvn test`, frontend lint and `tsc`, then e2e (`./test.sh`).
  4. Update the acceptance checklist in the issue body, and run `python3 scripts/issues/sync_issues.py check` if any file referenced by the issue moved.
- **Relevant Context:**
  - [`e2e/test_holds.py`](e2e/test_holds.py), [`e2e/helpers.py`](e2e/helpers.py)
  - [`BookingModal.tsx`](booking_system_frontend/src/components/bookings/BookingModal.tsx), [`services/api.ts`](booking_system_frontend/src/services/api.ts)
  - `e2e/docker-compose.e2e.yml`: Java and Python run together, with SQLite

## Notes for next sub-task
_(filled in during implementation: #149 response shape, final payload key names)_
