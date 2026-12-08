# Refund Preview on Cancel — Reviewed Plan (Issue #43)

Status: Draft · Reviewed. Source plan: [`REFUND_PREVIEW_PLAN.md`](REFUND_PREVIEW_PLAN.md) (unchanged).

## Summary

The cancel modal in `MyBookings.tsx` will show an **estimated** refund / fee / travel-credit / forfeit breakdown, fetched from a new backend-owned `GET /bookings/{booking_id}/cancellation-preview` endpoint. The endpoint is auto-exposed as an MCP tool. The tiers are 7+ days = 100% refund, 3–6 days = 75% refund / 10% fee / 15% credit, 1–2 days = 0% refund / 50% fee / 50% credit, and same-day = 0/0/0. An explicit `forfeit_amount` / `forfeit_percent` field covers whatever is not refund, fee or credit. `now` is injectable only on the service function, so the REST route and MCP tool cannot fake the clock. `cancel_booking` is unchanged and no money moves, so the UI labels the breakdown "Estimated". If the preview fails to load, the modal shows an inline error and still lets the user cancel.

## Key Decisions

| Decision | Choice | Rationale |
|---|---|---|
| 1–2 day tier percentages | 0% refund / 50% fee / 50% credit | The issue's 25% / 25% adds up to only 50%. It is treated as a typo so the tier sums to 100% |
| Same-day tier and the remainder | Keep 0/0/0 and add `forfeit_amount` / `forfeit_percent` to the schema for all tiers (forfeit = `price_paid` − refund − fee − credit) | Same-day is a total forfeit with no fee. An explicit field keeps the proportion bar honest in every tier and gives the UI a grey segment without client-side arithmetic |
| Time injection (`now`) | Service function argument only. The REST route and MCP tool take no `now` parameter | The endpoint is auto-exposed as an MCP tool, so a public `now` would let any client fake the clock and see a different tier than a real cancel would use. Tests call the service directly |
| Demo data | Leave the seed untouched | The separate rolling-schedule issue (`issues/bodies/new-rolling-schedule.md`) covers the 2099 seed problem. Until it lands, the live UI shows "Full Refund" only |
| Preview vs. actual cancel | Label the breakdown "Estimated". `cancel_booking` is unchanged | Refund processing is out of scope in issue #43, so the UI must not imply money moves |
| Preview fetch failure in the modal | Show an inline error and still allow cancelling | A preview bug or network failure must never trap a user in a booking |

## Changes to the Source Plan

- **Sub-Task 1:** add `forfeit_amount: int` and `forfeit_percent: int`. Change the 1–2 day example values to the new split.
- **Sub-Task 2:** change the 1–2 day tier to 0% / 50% / 50%. Compute `forfeit_amount` as the remainder, so rounding never makes the parts exceed `price_paid`. `now_override` stays a service-level parameter (a `datetime`, not a string).
- **Sub-Task 3:** remove the optional `now` query parameter from the route.
- **Sub-Task 4:** add a test that refund + fee + credit + forfeit equals `price_paid` in every tier. Inject `now` through the service call only.
- **Sub-Task 6:** the bar gets a grey forfeit segment fed by `forfeit_percent`. Add an "Estimated" label to the breakdown.

## Open Items

- Rounding: percentages of an integer `price_paid` can leave remainders. Decide which amount absorbs them (the plan assumes forfeit does).
- Timezone: naive `departure_time` values (`YYYY-MM-DD HH:MM`) are assumed to be UTC. This needs confirming against how `cancel_booking` and the flight search treat them.
- Authorisation: `cancel_booking` takes only `booking_id`, so the preview follows the same model. Ownership checks are out of scope but worth noting for issue #26 (403 for someone else's booking).
- Until the rolling-schedule issue lands, only the "Full Refund" tier is visible in the running app. The other tiers are covered by unit tests only.
- The "Non-refundable (Credit Only)" badge text applies to a tier that now carries a 50% credit. Confirm the wording with the product owner.

## Next Steps

1. Update `REFUND_PREVIEW_PLAN_REVIEWED.md` into the working plan, or copy the changes above into `REFUND_PREVIEW_PLAN.md`, then confirm sub-task order.
2. Sub-Task 1: add `CancellationPreview` (with forfeit fields) to `booking_system_backend/schemas.py`.
3. Sub-Task 2: add the policy helper and `get_cancellation_preview` to `booking_system_backend/services/booking.py`, returning `CancellationPreview | ErrorResponse`.
4. Sub-Task 3: add the route in `booking_system_backend/server.py` above the `FastApiMCP(app)` call.
5. Sub-Task 4: add `booking_system_backend/tests/test_cancellation_preview.py` and run the `verify` skill.
6. Sub-Task 5: add the `CancellationPreview` type and `getCancellationPreview` client in the frontend.
7. Sub-Task 6: update the cancel modal in `booking_system_frontend/src/pages/MyBookings.tsx`, then run the frontend lint and typecheck.
