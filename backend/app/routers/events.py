"""Event endpoints. Reads need a logged-in user; writes need an admin."""
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, require_admin
from app.models import User
from app.schemas import RowId, AddSeatsIn, BookingOut, BookIn, EventCreate, EventOut, EventSearchParams, EventUpdate
from app.services import booking_service, event_service

router = APIRouter(prefix="/api/events", tags=["events"], dependencies=[Depends(get_current_user)])


@router.post("", response_model=EventOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)])
def create_event(data: EventCreate, db: Session = Depends(get_db)):
    return event_service.create_event(db, data)


@router.get("", response_model=list[EventOut])
def list_events(db: Session = Depends(get_db)):
    return event_service.list_upcoming(db)


# NOTE: static paths such as /search must be declared before "/{event_id}".


@router.get("/search", response_model=list[EventOut])
def search_events(params: Annotated[EventSearchParams, Query()], db: Session = Depends(get_db)):
    return event_service.search_events(db, params)


@router.get("/{event_id}", response_model=EventOut)
def get_event(event_id: RowId, db: Session = Depends(get_db)):
    return event_service.get_event(db, event_id)


@router.put("/{event_id}", response_model=EventOut, dependencies=[Depends(require_admin)])
def update_event(event_id: RowId, data: EventUpdate, db: Session = Depends(get_db)):
    return event_service.update_event(db, event_id, data)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_admin)])
def delete_event(event_id: RowId, db: Session = Depends(get_db)):
    event_service.delete_event(db, event_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{event_id}/add-seats", response_model=EventOut, dependencies=[Depends(require_admin)])
def add_seats(event_id: RowId, data: AddSeatsIn, db: Session = Depends(get_db)):
    return event_service.add_seats(db, event_id, data.seats)


@router.post("/{event_id}/book", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
def book_event(
    event_id: RowId,
    data: BookIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return booking_service.book_tickets(db, user, event_id, data.tickets)
