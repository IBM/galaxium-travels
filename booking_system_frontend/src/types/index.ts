// API Data Models matching backend schemas

export type SeatClass = 'economy' | 'business' | 'galaxium';

export interface Flight {
  flight_id: number;
  origin: string;
  destination: string;
  departure_time: string;
  arrival_time: string;
  base_price: number;
  economy_seats_available: number;
  business_seats_available: number;
  galaxium_seats_available: number;
  economy_price: number;
  business_price: number;
  galaxium_price: number;
}

export interface Booking {
  booking_id: number;
  user_id: number;
  flight_id: number;
  status: 'booked' | 'cancelled' | 'completed';
  booking_time: string;
  seat_class: SeatClass;
  price_paid: number;
}

export interface User {
  user_id: number;
  name: string;
  email: string;
}

// Request/Response types
export interface BookingRequest {
  user_id: number;
  name: string;
  flight_id: number;
  seat_class?: SeatClass;
}

export interface UserRegistration {
  name: string;
  email: string;
}

// Estimated refund breakdown for cancelling a booking now (no money moves)
export interface CancellationPreview {
  policy_tier: string;
  policy_badge: string;
  price_paid: number;
  refund_amount: number;
  fee_amount: number;
  travel_credit_amount: number;
  forfeit_amount: number;
  refund_percent: number;
  fee_percent: number;
  credit_percent: number;
  forfeit_percent: number;
  departure_time: string;
  days_to_departure: number;
}

export interface ErrorResponse {
  success: false;
  error: string;
  error_code: string;
  details?: string;
}

// Extended types for UI
export interface BookingWithFlight extends Booking {
  flight?: Flight;
}

export interface FlightFilters {
  origin?: string;
  destination?: string;
  minPrice?: number;
  maxPrice?: number;
  searchTerm?: string;
}

// User context type
export interface UserContextType {
  user: User | null;
  setUser: (user: User | null) => void;
  logout: () => void;
}

// Java Inventory Hold Service types

export interface Quote {
  quoteId: string;
  flightId: number;
  seatClass: string;
  quantity: number;
  travelerId: number;
  travelerName: string;
  pricePerSeat: number;
  totalPrice: number;
  expiresAt: string;
  status: 'CREATED';
  createdAt: string;
}

export type HoldStatus = 'HELD' | 'EXPIRED' | 'CONFIRMED' | 'RELEASED' | 'CONFIRMATION_FAILED';

export interface Hold {
  holdId: string;
  quoteId: string;
  status: HoldStatus;
  reservedUntil: string;
  externalBookingReference?: string;
  errorMessage?: string;
  createdAt: string;
  updatedAt: string;
}

// Persisted hold data (stored in localStorage for MyBookings display)
export interface StoredHold {
  holdId: string;
  quoteId: string;
  flightId: number;
  seatClass: SeatClass;
  pricePerSeat: number;
  totalPrice: number;
  reservedUntil: string;
}

// Made with Bob
