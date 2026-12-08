from datetime import datetime, timedelta, timezone
from typing import cast

from sqlalchemy.orm import Session

from models import Booking, Flight, User
from schemas import BookingOut, CancellationPreview, ErrorResponse, SeatClass

# Price multipliers for each seat class
SEAT_CLASS_MULTIPLIERS = {
    'economy': 1.0,
    'business': 2.5,
    'galaxium': 5.0
}

# Cancellation policy, in descending order of time to departure. A booking falls in the first
# tier whose threshold it meets. Percentages are (refund, fee, credit, not returned) and sum to 100.
CANCELLATION_TIERS = [
    # (min time to departure, tier id, badge label, percentages, policy wording)
    (timedelta(days=7), 'full_refund', 'Full refund', (100, 0, 0, 0),
     "Cancelling 7 or more days before departure returns the full price."),
    (timedelta(days=3), 'partial_refund', 'Partial refund', (75, 10, 15, 0),
     ("Cancelling 3 to 7 days before departure returns 75% of the price. "
      "10% is kept as a cancellation fee and 15% is kept as travel credit.")),
    (timedelta(days=1), 'credit_only', 'Travel credit only', (0, 50, 50, 0),
     ("Cancelling 1 to 3 days before departure returns no cash. "
      "50% is kept as a cancellation fee and 50% is kept as travel credit.")),
    (timedelta.min, 'non_refundable', 'Non-refundable', (0, 0, 0, 100),
     "Cancelling less than 24 hours before departure, or after departure, returns nothing."),
]


def book_flight(db: Session, user_id: int, name: str, flight_id: int, seat_class: SeatClass = 'economy') -> BookingOut | ErrorResponse:
    """Book a seat on a specific flight for a user in the specified seat class."""
    # Validate seat class
    if seat_class not in SEAT_CLASS_MULTIPLIERS:
        return ErrorResponse(
            error="Invalid seat class",
            error_code="INVALID_SEAT_CLASS",
            details=f"Seat class '{seat_class}' is not valid. Valid options are: economy, business, galaxium."
        )
    
    # Check flight exists
    flight = db.query(Flight).filter(Flight.flight_id == flight_id).first()
    if not flight:
        return ErrorResponse(
            error="Flight not found",
            error_code="FLIGHT_NOT_FOUND",
            details=f"The specified flight_id {flight_id} does not exist in our system. Please check the flight_id or use list_flights to see available flights."
        )

    # Check seats available for the specific class
    if seat_class == 'economy':
        seats_available = flight.economy_seats_available
    elif seat_class == 'business':
        seats_available = flight.business_seats_available
    else:  # galaxium
        seats_available = flight.galaxium_seats_available
    
    if seats_available < 1:
        return ErrorResponse(
            error=f"No {seat_class} seats available",
            error_code="NO_SEATS_AVAILABLE",
            details=f"The flight has no available seats in {seat_class} class. Please try a different class or check other flights."
        )

    # Check user exists and name matches
    user = db.query(User).filter(User.user_id == user_id, User.name == name).first()
    if not user:
        existing_user = db.query(User).filter(User.user_id == user_id).first()
        if existing_user:
            return ErrorResponse(
                error="Name mismatch",
                error_code="NAME_MISMATCH",
                details=f"User ID {user_id} exists but the name '{name}' does not match the registered name '{existing_user.name}'. Please verify the user's name or use the correct name for this user ID."
            )
        else:
            return ErrorResponse(
                error="User not found",
                error_code="USER_NOT_FOUND",
                details=f"User with ID {user_id} is not registered in our system. The user might need to register first, or you may need to check if the user_id is correct."
            )

    # Calculate price based on seat class
    price_paid = int(flight.base_price * SEAT_CLASS_MULTIPLIERS[seat_class])

    # Decrement the correct seat class counter
    if seat_class == 'economy':
        flight.economy_seats_available -= 1
    elif seat_class == 'business':
        flight.business_seats_available -= 1
    else:  # galaxium
        flight.galaxium_seats_available -= 1

    # Create booking
    new_booking = Booking(
        user_id=user_id,
        flight_id=flight_id,
        status="booked",
        booking_time=datetime.now(tz=timezone.utc).isoformat(),
        seat_class=seat_class,
        price_paid=price_paid
    )
    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)
    return BookingOut.model_validate(new_booking)


def cancel_booking(db: Session, booking_id: int) -> BookingOut | ErrorResponse:
    """Cancel an existing booking by its booking_id and restore seat to correct class."""
    booking = db.query(Booking).filter(Booking.booking_id == booking_id).first()
    if not booking:
        return ErrorResponse(
            error="Booking not found",
            error_code="BOOKING_NOT_FOUND",
            details=f"Booking with ID {booking_id} not found. The booking may have been deleted or the booking_id may be incorrect. Please verify the booking_id or check if the booking exists."
        )

    if booking.status == "cancelled":
        return ErrorResponse(
            error="Booking already cancelled",
            error_code="ALREADY_CANCELLED",
            details=f"Booking {booking_id} is already cancelled and cannot be cancelled again. The booking status is currently '{booking.status}'. If you need to make changes, please contact support."
        )

    # Restore seat to the correct class
    flight = db.query(Flight).filter(Flight.flight_id == booking.flight_id).first()
    if flight:
        if booking.seat_class == 'economy':
            flight.economy_seats_available += 1
        elif booking.seat_class == 'business':
            flight.business_seats_available += 1
        elif booking.seat_class == 'galaxium':
            flight.galaxium_seats_available += 1

    booking.status = "cancelled"
    db.commit()
    db.refresh(booking)
    return BookingOut.model_validate(booking)


def _parse_departure(departure_time: str) -> datetime:
    """Parse a flight departure string (space or 'T' separated, optional 'Z') into an aware UTC datetime.

    Strings without a timezone are treated as UTC.
    """
    parsed = datetime.fromisoformat(departure_time)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def get_cancellation_preview(db: Session, booking_id: int, now: datetime | None = None) -> CancellationPreview | ErrorResponse:
    """Preview the refund, fee and travel credit if a booking were cancelled now. Read-only.

    `now` must be timezone-aware; it defaults to the current UTC time and exists so tests can pick a tier.
    """
    booking = db.query(Booking).filter(Booking.booking_id == booking_id).first()
    if not booking:
        return ErrorResponse(
            error="Booking not found",
            error_code="BOOKING_NOT_FOUND",
            details=f"Booking with ID {booking_id} not found. The booking may have been deleted or the booking_id may be incorrect. Please verify the booking_id or check if the booking exists."
        )

    if booking.status == "cancelled":
        return ErrorResponse(
            error="Booking already cancelled",
            error_code="ALREADY_CANCELLED",
            details=f"Booking {booking_id} is already cancelled, so there is nothing to preview. The booking status is currently '{booking.status}'."
        )

    flight = db.query(Flight).filter(Flight.flight_id == booking.flight_id).first()
    if not flight:
        return ErrorResponse(
            error="Flight not found",
            error_code="FLIGHT_NOT_FOUND",
            details=f"The flight for booking {booking_id} does not exist in our system."
        )

    now = now or datetime.now(tz=timezone.utc)
    time_to_departure = _parse_departure(cast(str, flight.departure_time)) - now
    price_paid = cast(int, booking.price_paid)

    _, tier, label, percentages, policy_text = next(
        t for t in CANCELLATION_TIERS if time_to_departure >= t[0]
    )

    # Floor each share, then give the rounding remainder to the largest share so the amounts sum to the price.
    amounts = [price_paid * pct // 100 for pct in percentages]
    amounts[percentages.index(max(percentages))] += price_paid - sum(amounts)
    refund, fee, credit, not_returned = amounts

    return CancellationPreview(
        booking_id=cast(int, booking.booking_id),
        price_paid=price_paid,
        tier=tier,
        tier_label=label,
        policy_text=policy_text,
        refund_amount=refund,
        fee_amount=fee,
        credit_amount=credit,
        not_returned_amount=not_returned,
    )


def get_bookings(db: Session, user_id: int) -> list[BookingOut]:
    """Retrieve all bookings for a specific user."""
    bookings = db.query(Booking).filter(Booking.user_id == user_id).all()
    return [BookingOut.model_validate(b) for b in bookings]
