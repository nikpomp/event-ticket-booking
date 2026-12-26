"""Booking and cancellation rules.

Concurrency: the event row is locked (SELECT ... FOR UPDATE) while seats are
read and changed, so two requests can never both claim the last seat. For
cancellation the booking row is locked first, which makes a double cancel
return seats only once.
"""
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.errors import ConflictError, ForbiddenError, NotFoundError, ValidationFailure
from app.models import BOOKING_CANCELLED, BOOKING_CONFIRMED, Booking, User, utcnow
from app.services.event_service import get_event

MAX_TOTAL = Decimal("9999999999.99")  # largest value bookings.total_price holds


def book_tickets(db: Session, user: User, event_id: int, tickets: int) -> Booking:
    event = get_event(db, event_id, lock=True)
    if event.has_started:
        raise ConflictError("This event has already started and can no longer be booked")
    if event.seats_available == 0:
        raise ValidationFailure("This event is sold out")
    if tickets > event.seats_available:
        raise ValidationFailure(f"Only {event.seats_available} seats available")

    total_price = event.price * tickets
    if total_price > MAX_TOTAL:
        raise ValidationFailure("The total is too large for one booking. Book fewer tickets")

    event.seats_available -= tickets
    booking = Booking(
        user_id=user.id,
        event_id=event.id,
        tickets=tickets,
        total_price=total_price,
        status=BOOKING_CONFIRMED,
    )
    db.add(booking)
    db.commit()
    return booking


def list_user_bookings(db: Session, user: User) -> list[Booking]:
    stmt = (
        select(Booking)
        .where(Booking.user_id == user.id)
        .options(selectinload(Booking.event))
        .order_by(Booking.booked_at.desc(), Booking.id.desc())
    )
    return list(db.scalars(stmt))


def cancel_booking(db: Session, user: User, booking_id: int) -> Booking:
    booking = db.scalar(select(Booking).where(Booking.id == booking_id).with_for_update())
    if booking is None:
        raise NotFoundError("Booking not found")
    if booking.user_id != user.id:
        raise ForbiddenError("You can only cancel your own bookings")
    if booking.status == BOOKING_CANCELLED:
        raise ConflictError("This booking is already cancelled")

    event = get_event(db, booking.event_id, lock=True)
    if event.has_started:
        raise ConflictError("This event has already started; the booking can no longer be cancelled")

    booking.status = BOOKING_CANCELLED
    booking.cancelled_at = utcnow()
    event.seats_available += booking.tickets
    db.commit()
    return booking
