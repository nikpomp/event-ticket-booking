from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.main import app
from app.models import Event
from tests.conftest import PASSWORD
from tests.test_events import insert_past_event


def book(client, event_id, tickets, headers):
    return client.post(f"/api/events/{event_id}/book", json={"tickets": tickets}, headers=headers)


def seats_of(client, event_id, headers):
    return client.get(f"/api/events/{event_id}", headers=headers).json()["seats_available"]


# ---- booking ------------------------------------------------------------

def test_booking_creates_confirmed_record_and_reduces_seats(client, user_headers, make_event):
    event = make_event(seats_available=10, price="49.99")
    resp = book(client, event["id"], 2, user_headers)
    assert resp.status_code == 201
    body = resp.json()
    assert body["event_id"] == event["id"]
    assert body["tickets"] == 2
    assert body["total_price"] == "99.98"
    assert body["status"] == "confirmed"
    assert body["booked_at"]
    assert body["event"]["name"] == "Rock Night"
    assert seats_of(client, event["id"], user_headers) == 8


def test_booking_requires_authentication(client, make_event):
    event = make_event()
    assert client.post(f"/api/events/{event['id']}/book", json={"tickets": 1}).status_code == 401


def test_booking_missing_event_returns_404(client, user_headers):
    assert book(client, 9999, 1, user_headers).status_code == 404


def test_total_price_is_snapshot_of_price_at_booking_time(client, admin_headers, user_headers, make_event):
    event = make_event(price="20.00", seats_available=10)
    first = book(client, event["id"], 2, user_headers).json()
    client.put(f"/api/events/{event['id']}", json={"price": "30.00"}, headers=admin_headers)
    second = book(client, event["id"], 1, user_headers).json()
    assert first["total_price"] == "40.00"
    assert second["total_price"] == "30.00"
    mine = {b["id"]: b for b in client.get("/api/bookings/me", headers=user_headers).json()}
    assert mine[first["id"]]["total_price"] == "40.00"  # unchanged by the later price edit


def test_invalid_ticket_counts_are_rejected_and_seats_unchanged(client, user_headers, make_event):
    event = make_event(seats_available=5)
    for bad in (0, -1, 1.5, "2", None, True):
        resp = book(client, event["id"], bad, user_headers)
        assert resp.status_code == 422, bad
    assert client.post(f"/api/events/{event['id']}/book", json={}, headers=user_headers).status_code == 422
    assert seats_of(client, event["id"], user_headers) == 5


def test_cannot_book_more_than_available_seats(client, user_headers, make_event):
    event = make_event(seats_available=3)
    resp = book(client, event["id"], 4, user_headers)
    assert resp.status_code == 422
    assert "3" in resp.json()["detail"]  # tells the user how many seats are left
    assert seats_of(client, event["id"], user_headers) == 3


def test_can_book_exactly_the_remaining_seats_then_event_is_sold_out(client, user_headers, other_user_headers, make_event):
    event = make_event(seats_available=3)
    assert book(client, event["id"], 3, user_headers).status_code == 201
    assert seats_of(client, event["id"], user_headers) == 0
    resp = book(client, event["id"], 1, other_user_headers)
    assert resp.status_code == 422
    assert "sold out" in resp.json()["detail"].lower()


def test_cannot_book_event_that_has_already_started(client, user_headers, db):
    event = insert_past_event(db)
    resp = book(client, event.id, 1, user_headers)
    assert resp.status_code == 409
    assert "started" in resp.json()["detail"].lower()
    db.refresh(event)
    assert event.seats_available == 10


def test_concurrent_bookings_never_oversell(client, make_event, user_headers):
    event = make_event(seats_available=5)
    token = user_headers["Authorization"]

    def attempt(_):
        with TestClient(app) as c:
            return c.post(
                f"/api/events/{event['id']}/book", json={"tickets": 1}, headers={"Authorization": token}
            ).status_code

    with ThreadPoolExecutor(max_workers=10) as pool:
        codes = list(pool.map(attempt, range(10)))
    assert codes.count(201) == 5
    assert codes.count(422) == 5
    assert seats_of(client, event["id"], user_headers) == 0


# ---- my bookings --------------------------------------------------------

def test_my_bookings_is_empty_for_new_user(client, user_headers):
    resp = client.get("/api/bookings/me", headers=user_headers)
    assert resp.status_code == 200
    assert resp.json() == []


def test_my_bookings_lists_only_own_bookings_newest_first(client, user_headers, other_user_headers, make_event):
    a = make_event(code="A")
    b = make_event(code="B")
    first = book(client, a["id"], 1, user_headers).json()
    second = book(client, b["id"], 2, user_headers).json()
    book(client, a["id"], 1, other_user_headers)
    resp = client.get("/api/bookings/me", headers=user_headers)
    assert [x["id"] for x in resp.json()] == [second["id"], first["id"]]
    assert all("event" in x for x in resp.json())


def test_my_bookings_marks_whether_booking_can_be_cancelled(client, user_headers, make_event):
    event = make_event()
    book(client, event["id"], 1, user_headers)
    assert client.get("/api/bookings/me", headers=user_headers).json()[0]["can_cancel"] is True


# ---- cancellation -------------------------------------------------------

def test_cancel_marks_booking_cancelled_and_returns_seats(client, user_headers, make_event):
    event = make_event(seats_available=10)
    booking = book(client, event["id"], 4, user_headers).json()
    assert seats_of(client, event["id"], user_headers) == 6
    resp = client.post(f"/api/bookings/{booking['id']}/cancel", headers=user_headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "cancelled"
    assert resp.json()["can_cancel"] is False
    assert seats_of(client, event["id"], user_headers) == 10


def test_booking_cannot_be_cancelled_twice(client, user_headers, make_event):
    event = make_event(seats_available=10)
    booking = book(client, event["id"], 2, user_headers).json()
    client.post(f"/api/bookings/{booking['id']}/cancel", headers=user_headers)
    resp = client.post(f"/api/bookings/{booking['id']}/cancel", headers=user_headers)
    assert resp.status_code == 409
    assert "already cancelled" in resp.json()["detail"].lower()
    assert seats_of(client, event["id"], user_headers) == 10  # seats returned only once


def test_only_the_owner_can_cancel(client, user_headers, other_user_headers, admin_headers, make_event):
    event = make_event(seats_available=10)
    booking = book(client, event["id"], 2, user_headers).json()
    for headers in (other_user_headers, admin_headers):
        resp = client.post(f"/api/bookings/{booking['id']}/cancel", headers=headers)
        assert resp.status_code == 403
    assert seats_of(client, event["id"], user_headers) == 8


def test_cancel_requires_authentication(client, user_headers, make_event):
    event = make_event()
    booking = book(client, event["id"], 1, user_headers).json()
    assert client.post(f"/api/bookings/{booking['id']}/cancel").status_code == 401


def test_cancel_missing_booking_returns_404(client, user_headers):
    assert client.post("/api/bookings/9999/cancel", headers=user_headers).status_code == 404


def test_cannot_cancel_after_event_has_started(client, user_headers, make_event, db):
    event = make_event(seats_available=10)
    booking = book(client, event["id"], 2, user_headers).json()
    row = db.get(Event, event["id"])
    row.starts_at = datetime.now(timezone.utc) - timedelta(minutes=5)
    db.commit()

    resp = client.post(f"/api/bookings/{booking['id']}/cancel", headers=user_headers)
    assert resp.status_code == 409
    assert "started" in resp.json()["detail"].lower()
    mine = client.get("/api/bookings/me", headers=user_headers).json()[0]
    assert mine["status"] == "confirmed" and mine["can_cancel"] is False
    db.refresh(row)
    assert row.seats_available == 8


# ---- interaction with event deletion ------------------------------------

def test_cannot_delete_event_that_has_bookings(client, admin_headers, user_headers, make_event):
    event = make_event()
    book(client, event["id"], 1, user_headers)
    resp = client.delete(f"/api/events/{event['id']}", headers=admin_headers)
    assert resp.status_code == 409
    assert "booking" in resp.json()["detail"].lower()
