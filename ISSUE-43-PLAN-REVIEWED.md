# Issue #43: Refund Preview on Cancel — Implementation Plan (Reviewed)

## Summary
The cancellation workflow is updated with a read-only backend endpoint `GET /bookings/{booking_id}/cancellation-preview` that calculates refund, fee, and travel credit breakdown across four time tiers before cancellation is confirmed. The 1 to under 3 day tier is finalized at 0% refund, 50% fee, and 50% credit. If the preview fails to load, the modal presents a graceful fallback disclaimer while keeping cancellation unblocked, and upon successful cancellation, the toast reflects the calculated refund breakdown.

## Key Decisions

| Decision | Choice | Rationale |
|---|---|---|
| **Tier Breakdown (1 to under 3 days)** | 0% cash refund, 50% cancellation fee, 50% travel credit | Resolves the 50% discrepancy in the original issue specification with an equal split between fee and credit. |
| **API Failure / Loading Fallback** | Display fallback policy disclaimer and keep "Confirm Cancellation" enabled | Ensures travelers are never trapped or prevented from cancelling their booking if preview endpoint experiences latency or error. |
| **Post-Cancellation Feedback** | Dynamic success toast showing refund amount (e.g., "Booking cancelled. 750,000 cr refund initiated.") | Leverages cached preview data in modal state to immediately reinforce transparency and reassure the traveller. |
| **Departure Time Interpretation** | Under 24h to departure = same-day total forfeit; naive strings parsed as UTC | Matches seeded date formatting and avoids timezone ambiguity across multi-planetary routes. |

## Open Items
- Confirm whether travel credit vouchers should be recorded in future wallet/voucher service milestones.
- Verify that unit tests cover all boundary conditions for 24h, 72h, and 7d thresholds with integer rounding.

## Next Steps
1. **Backend Service & Schemas**: Implement `CancellationPreview` schema and `get_cancellation_preview` in `services/booking.py`.
2. **Backend Unit Tests**: Add test cases covering all 4 tiers, UTC/naive date parsing, and error statuses in `tests/test_services.py`.
3. **Backend REST Route**: Expose `GET /bookings/{booking_id}/cancellation-preview` above `FastApiMCP(app)` in `server.py` and add REST tests.
4. **Frontend API & Types**: Add `CancellationPreview` interface to `types/index.ts` and `getCancellationPreview` in `api.ts`.
5. **Frontend UI**: Create cancellation breakdown component in `components/bookings/` and update `MyBookings.tsx` with preview state, fallback message, and dynamic toast.
6. **Verification**: Run `verify` checks (pytest, lint, typecheck, build) to ensure zero regressions.
