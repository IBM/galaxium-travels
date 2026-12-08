import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from models import Booking, Flight, User
from schemas import CancellationPreview, ErrorResponse
from services import booking

NOW = datetime(2030, 1, 1, 12, 0, tzinfo=timezone.utc)


def _make_booking(db, departure_time: str, price_paid: int = 1000, status: str = "booked") -> int:
    db.add(User(name="Test User", email="test@example.com"))
    db.add(Flight(
        origin="Earth",
        destination="Mars",
        departure_time=departure_time,
        arrival_time="2099-01-01 17:00",
        base_price=price_paid,
        economy_seats_available=5,
        business_seats_available=3,
        galaxium_seats_available=1,
    ))
    db.commit()
    user_obj = db.query(User).first()
    flight_obj = db.query(Flight).first()
    db.add(Booking(
        user_id=user_obj.user_id,
        flight_id=flight_obj.flight_id,
        status=status,
        booking_time="2029-12-01 10:00",
        seat_class="economy",
        price_paid=price_paid,
    ))
    db.commit()
    return db.query(Booking).first().booking_id


def _departing_in(delta: timedelta) -> str:
    return (NOW + delta).strftime("%Y-%m-%d %H:%M")


class TestCancellationTiers:
    def test_seven_plus_days_full_refund(self, db_session):
        booking_id = _make_booking(db_session, _departing_in(timedelta(days=7)))
        result = booking.get_cancellation_preview(db_session, booking_id, now_override=NOW)
        assert isinstance(result, CancellationPreview)
        assert result.policy_tier == "7+ Days Out"
        assert result.policy_badge == "Full Refund ✓"
        assert (result.refund_amount, result.fee_amount, result.travel_credit_amount) == (1000, 0, 0)
        assert result.forfeit_amount == 0
        assert result.days_to_departure == 7.0

    def test_three_to_six_days_partial_refund(self, db_session):
        booking_id = _make_booking(db_session, _departing_in(timedelta(days=5)))
        result = booking.get_cancellation_preview(db_session, booking_id, now_override=NOW)
        assert isinstance(result, CancellationPreview)
        assert result.policy_tier == "3-6 Days Out"
        assert (result.refund_amount, result.fee_amount, result.travel_credit_amount) == (750, 100, 150)
        assert (result.refund_percent, result.fee_percent, result.credit_percent) == (75, 10, 15)
        assert result.forfeit_amount == 0

    def test_one_to_two_days_credit_only(self, db_session):
        booking_id = _make_booking(db_session, _departing_in(timedelta(days=2)))
        result = booking.get_cancellation_preview(db_session, booking_id, now_override=NOW)
        assert isinstance(result, CancellationPreview)
        assert result.policy_tier == "1-2 Days Out"
        assert result.policy_badge == "Non-refundable (Credit Only)"
        assert (result.refund_amount, result.fee_amount, result.travel_credit_amount) == (0, 500, 500)
        assert result.forfeit_amount == 0

    def test_same_day_total_forfeit(self, db_session):
        booking_id = _make_booking(db_session, _departing_in(timedelta(hours=5)))
        result = booking.get_cancellation_preview(db_session, booking_id, now_override=NOW)
        assert isinstance(result, CancellationPreview)
        assert result.policy_tier == "Same-day"
        assert result.policy_badge == "Non-refundable"
        assert (result.refund_amount, result.fee_amount, result.travel_credit_amount) == (0, 0, 0)
        assert result.forfeit_amount == 1000
        assert result.forfeit_percent == 100

    def test_already_departed_is_same_day_tier(self, db_session):
        booking_id = _make_booking(db_session, _departing_in(timedelta(days=-3)))
        result = booking.get_cancellation_preview(db_session, booking_id, now_override=NOW)
        assert isinstance(result, CancellationPreview)
        assert result.policy_tier == "Same-day"

    @pytest.mark.parametrize("days", [10, 5, 2, 0.5])
    @pytest.mark.parametrize("price", [1000, 999, 1, 12345])
    def test_parts_sum_to_price_paid(self, db_session, days, price):
        booking_id = _make_booking(db_session, _departing_in(timedelta(days=days)), price_paid=price)
        result = booking.get_cancellation_preview(db_session, booking_id, now_override=NOW)
        assert isinstance(result, CancellationPreview)
        assert (
            result.refund_amount + result.fee_amount + result.travel_credit_amount + result.forfeit_amount
            == result.price_paid
        )
        assert (
            result.refund_percent + result.fee_percent + result.credit_percent + result.forfeit_percent == 100
        )
        assert result.forfeit_amount >= 0


class TestDepartureTimeFormats:
    def test_space_separated_format(self):
        assert booking.parse_datetime("2030-01-08 12:00") == datetime(2030, 1, 8, 12, 0, tzinfo=timezone.utc)

    def test_iso_z_format(self):
        assert booking.parse_datetime("2030-01-08T12:00:00Z") == datetime(2030, 1, 8, 12, 0, tzinfo=timezone.utc)

    def test_iso_offset_is_converted_to_utc(self):
        assert booking.parse_datetime("2030-01-08T14:00:00+02:00") == datetime(
            2030, 1, 8, 12, 0, tzinfo=timezone.utc
        )

    def test_iso_z_departure_used_in_preview(self, db_session):
        booking_id = _make_booking(db_session, "2030-01-09T12:00:00Z")
        result = booking.get_cancellation_preview(db_session, booking_id, now_override=NOW)
        assert isinstance(result, CancellationPreview)
        assert result.policy_tier == "7+ Days Out"
        assert result.days_to_departure == 8.0


class TestPreviewErrors:
    def test_booking_not_found(self, db_session):
        result = booking.get_cancellation_preview(db_session, 999)
        assert isinstance(result, ErrorResponse)
        assert result.error_code == "BOOKING_NOT_FOUND"

    def test_booking_already_cancelled(self, db_session):
        booking_id = _make_booking(db_session, "2099-01-01 09:00", status="cancelled")
        result = booking.get_cancellation_preview(db_session, booking_id)
        assert isinstance(result, ErrorResponse)
        assert result.error_code == "ALREADY_CANCELLED"

    def test_invalid_departure_time(self, db_session):
        booking_id = _make_booking(db_session, "not-a-date")
        result = booking.get_cancellation_preview(db_session, booking_id)
        assert isinstance(result, ErrorResponse)
        assert result.error_code == "INVALID_DEPARTURE_TIME"

    def test_preview_does_not_cancel(self, db_session):
        booking_id = _make_booking(db_session, "2099-01-01 09:00")
        booking.get_cancellation_preview(db_session, booking_id)
        assert db_session.query(Booking).first().status == "booked"


class TestPreviewEndpoint:
    def test_endpoint_returns_preview(self, client, db_session):
        booking_id = _make_booking(db_session, "2099-01-01 09:00")
        response = client.get(f"/bookings/{booking_id}/cancellation-preview")
        assert response.status_code == 200
        data = response.json()
        assert data["policy_tier"] == "7+ Days Out"
        assert data["refund_amount"] == 1000

    def test_endpoint_ignores_now_query_param(self, client, db_session):
        booking_id = _make_booking(db_session, "2099-01-01 09:00")
        response = client.get(f"/bookings/{booking_id}/cancellation-preview?now=2099-01-01T08:00:00Z")
        assert response.status_code == 200
        assert response.json()["policy_tier"] == "7+ Days Out"

    def test_endpoint_not_found(self, client, db_session):
        response = client.get("/bookings/999/cancellation-preview")
        assert response.status_code == 404

    def test_endpoint_already_cancelled(self, client, db_session):
        booking_id = _make_booking(db_session, "2099-01-01 09:00", status="cancelled")
        response = client.get(f"/bookings/{booking_id}/cancellation-preview")
        assert response.status_code == 409
