"""Event management rules."""
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import ConflictError, NotFoundError, ValidationFailure
from app.models import Booking, Event, utcnow
from app.schemas import MAX_INT, EventCreate, EventSearchParams, EventUpdate

DUPLICATE_CODE_MESSAGE = "An event with this code already exists"


def get_event(db: Session, event_id: int, *, lock: bool = False) -> Event:
    """Fetch an event or raise NotFoundError. lock=True takes a row lock (SELECT ... FOR UPDATE)."""
    stmt = select(Event).where(Event.id == event_id)
    if lock:
        stmt = stmt.with_for_update()
    event = db.scalar(stmt)
    if event is None:
        raise NotFoundError("Event not found")
    return event


def list_upcoming(db: Session) -> list[Event]:
    stmt = select(Event).where(Event.starts_at > utcnow()).order_by(Event.starts_at, Event.id)
    return list(db.scalars(stmt))


def _contains(column, text: str):
    """Case-insensitive 'contains' that treats %, _ and \\ in user input literally."""
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return column.ilike(f"%{escaped}%", escape="\\")


def search_events(db: Session, params: EventSearchParams) -> list[Event]:
    """Upcoming events matching every supplied filter, soonest first."""
    stmt = select(Event).where(Event.starts_at > utcnow())
    if params.name:
        stmt = stmt.where(_contains(Event.name, params.name))
    if params.venue:
        stmt = stmt.where(_contains(Event.venue, params.venue))
    if params.category:
        stmt = stmt.where(func.lower(Event.category) == params.category.lower())
    if params.date_from is not None:
        stmt = stmt.where(Event.starts_at >= params.date_from)
    if params.date_to is not None:
        stmt = stmt.where(Event.starts_at <= params.date_to)
    if params.min_price is not None:
        stmt = stmt.where(Event.price >= params.min_price)
    if params.max_price is not None:
        stmt = stmt.where(Event.price <= params.max_price)
    return list(db.scalars(stmt.order_by(Event.starts_at, Event.id)))


def _code_in_use(db: Session, code: str, *, exclude_id: int | None = None) -> bool:
    stmt = select(Event.id).where(Event.code == code)
    if exclude_id is not None:
        stmt = stmt.where(Event.id != exclude_id)
    return db.scalar(stmt) is not None


def _commit(db: Session) -> None:
    """Commit, translating the unique-code race (two concurrent writers) into a clean conflict."""
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ConflictError(DUPLICATE_CODE_MESSAGE)


def create_event(db: Session, data: EventCreate) -> Event:
    if _code_in_use(db, data.code):
        raise ConflictError(DUPLICATE_CODE_MESSAGE)
    event = Event(**data.model_dump())
    db.add(event)
    _commit(db)
    return event


def update_event(db: Session, event_id: int, data: EventUpdate) -> Event:
    event = get_event(db, event_id, lock=True)
    changes = data.model_dump(exclude_none=True)
    if "code" in changes and _code_in_use(db, changes["code"], exclude_id=event.id):
        raise ConflictError(DUPLICATE_CODE_MESSAGE)
    for field, value in changes.items():
        setattr(event, field, value)
    _commit(db)
    return event


def delete_event(db: Session, event_id: int) -> None:
    event = get_event(db, event_id, lock=True)
    if db.scalar(select(Booking.id).where(Booking.event_id == event.id).limit(1)) is not None:
        raise ConflictError("Cannot delete an event that has bookings")
    db.delete(event)
    db.commit()


def add_seats(db: Session, event_id: int, seats: int) -> Event:
    event = get_event(db, event_id, lock=True)
    if event.seats_available + seats > MAX_INT:
        raise ValidationFailure(f"An event can have at most {MAX_INT} seats")
    event.seats_available += seats
    db.commit()
    return event
