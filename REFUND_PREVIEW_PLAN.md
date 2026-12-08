# CANCELLATION REFUND PREVIEW PLAN

## Top-Level Overview
This plan outlines the implementation of Issue #43, providing a detailed breakdown of refunds, fees, and travel credits when a passenger previews canceling their flight.

By introducing a new backend endpoint `GET /bookings/{booking_id}/cancellation-preview`, the application will evaluate standard cancellation tiers based on the time remaining until flight departure. The React frontend will consume this endpoint to render a rich, visual cancellation breakdown directly in the cancel confirmation dialog, complete with a segmented proportion bar and clear policy-tier badging.

---

## Sub-Tasks

### Sub-Task 1: Backend Data Model Definition
- **Intent:** Define the data structures for backend and frontend representation of a cancellation preview.
- **Expected Outcomes:**
  - Pydantic model `CancellationPreview` added to `booking_system_backend/schemas.py`.
- **Todo List:**
  1. Add `CancellationPreview` class to `booking_system_backend/schemas.py`.
  2. Include fields:
     - `policy_tier`: `str` (e.g., "7+ Days Out", "3-6 Days Out", "1-2 Days Out", "Same-day")
     - `policy_badge`: `str` (e.g., "Full Refund ✓", "Partial Refund", "Non-refundable (Credit Only)", "Non-refundable")
     - `refund_amount`: `int` (portion returned to original payment)
     - `fee_amount`: `int` (cancellation fee kept by airline)
     - `travel_credit_amount`: `int` (portion returned as travel credit)
     - `price_paid`: `int` (total price paid for booking)
     - `refund_percent`: `int` (percentage of refund)
     - `fee_percent`: `int` (percentage of fee)
     - `credit_percent`: `int` (percentage of credit)
     - `departure_time`: `str` (formatted departure date/time)
     - `days_to_departure`: `float` (float representation of days left)
- **Relevant Context:**
  - `booking_system_backend/schemas.py`
- **Status:** `[ ] pending`

### Sub-Task 2: Service-Layer Logic
- **Intent:** Implement the cancellation policy rules, duration parsing, and amount calculation in the backend service layer.
- **Expected Outcomes:**
  - Core calculations and policy logic added to booking service.
- **Todo List:**
  1. Implement `parse_datetime(dt_str: str) -> datetime` to gracefully handle both `"YYYY-MM-DD HH:MM"` and `"YYYY-MM-DDTHH:MM:SSZ"`.
  2. Implement `get_cancellation_preview(db: Session, booking_id: int, now_override: str | None = None)` in `booking_system_backend/services/booking.py`.
  3. Map the time difference (`departure_time - now`) to the correct policy tier:
     - `days_to_departure >= 7.0` -> 100% refund, 0% fee, 0% credit ("7+ Days Out", "Full Refund ✓")
     - `3.0 <= days_to_departure < 7.0` -> 75% refund, 10% fee, 15% credit ("3-6 Days Out", "Partial Refund")
     - `1.0 <= days_to_departure < 3.0` -> 0% refund, 25% fee, 25% credit ("1-2 Days Out", "Non-refundable (Credit Only)")
     - `days_to_departure < 1.0` -> 0% refund, 0% fee, 0% credit ("Same-day", "Non-refundable")
  4. Perform integrity checks: raise or return `ErrorResponse` if booking is not found or already cancelled.
- **Relevant Context:**
  - `booking_system_backend/services/booking.py`
- **Status:** `[ ] pending`

### Sub-Task 3: Backend API Endpoint & MCP Integration
- **Intent:** Expose the logic via a REST API endpoint and verify it is automatically loaded by the FastApiMCP instance.
- **Expected Outcomes:**
  - A functioning, documented `GET /bookings/{booking_id}/cancellation-preview` endpoint.
- **Todo List:**
  1. Add `GET /bookings/{booking_id}/cancellation-preview` route to `booking_system_backend/server.py`.
  2. Allow an optional `now` query parameter to override current time for easy testing and debugging.
  3. Ensure the endpoint is declared above `mcp = FastApiMCP(app)` to make it available as an MCP tool.
- **Relevant Context:**
  - `booking_system_backend/server.py`
- **Status:** `[ ] pending`

### Sub-Task 4: Backend Unit Tests
- **Intent:** Thoroughly verify policy calculations under all 4 tiers, timezone parsing, and error flows.
- **Expected Outcomes:**
  - A passing backend unit test suite with high test coverage for preview logic.
- **Todo List:**
  1. Add a new test suite file `booking_system_backend/tests/test_cancellation_preview.py`.
  2. Write unit tests covering:
     - 7+ days out (100% refund)
     - 3-6 days out (75% refund, 10% fee, 15% credit)
     - 1-2 days out (0% refund, 25% fee, 25% credit)
     - Same-day (total forfeit)
     - Error: Booking not found
     - Error: Booking already cancelled
     - Correct handling of `"YYYY-MM-DD HH:MM"` and `"YYYY-MM-DDTHH:MM:SSZ"` formats
- **Relevant Context:**
  - `booking_system_backend/tests/test_services.py`
- **Status:** `[ ] pending`

### Sub-Task 5: Frontend Type and API Client Extensions
- **Intent:** Define frontend data model and create API call function to retrieve preview.
- **Expected Outcomes:**
  - TypeScript structures and API client ready for UI integration.
- **Todo List:**
  1. Add `CancellationPreview` interface to `booking_system_frontend/src/types/index.ts`.
  2. Implement `getCancellationPreview(bookingId: number): Promise<CancellationPreview | ErrorResponse>` in `booking_system_frontend/src/services/api.ts`.
- **Relevant Context:**
  - `booking_system_frontend/src/types/index.ts`
  - `booking_system_frontend/src/services/api.ts`
- **Status:** `[ ] pending`

### Sub-Task 6: Rich Cancellation UI in Modal
- **Intent:** Update the Cancel Modal in `MyBookings.tsx` to dynamically load and display the cancellation preview.
- **Expected Outcomes:**
  - An interactive, informative cancel experience that adheres to design criteria.
- **Todo List:**
  1. When clicking "Cancel" on a booking, fetch the cancellation preview for `bookingToCancel` before opening or as part of the modal opening.
  2. Manage state inside `MyBookings.tsx` for `previewLoading`, `previewData`, and `previewError`.
  3. Inside the cancellation `Modal`, render:
     - A loading spinner if `previewLoading` is true.
     - A policy tier badge (e.g. `bg-alien-green/10 text-alien-green` for Full Refund) at the top of the dialog.
     - A segmented proportion bar representing the refund (green), credit (purple), fee (orange/pink), and forfeit (grey/empty) proportions of the payment.
     - A detailed row-by-row breakdown with scannable icons (refund: `Undo2` or `RotateCcw`, fee: `XCircle`, credit: `Ticket`).
     - A "You'll receive back" summary row at the bottom, separated by a divider.
  4. Ensure the cancel action can still be submitted if the preview fetch fails (resilient fallback).
- **Relevant Context:**
  - `booking_system_frontend/src/pages/MyBookings.tsx`
- **Status:** `[ ] pending`
