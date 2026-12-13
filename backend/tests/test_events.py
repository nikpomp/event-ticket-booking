from datetime import datetime, timedelta, timezone

from app.models import Event
from tests.conftest import event_payload, future


def insert_past_event(db, code="OLD-1", **overrides):
    """Events in the past can't be created via a sensible flow, so insert directly."""
    event = Event(
        code=code,
        name="Old Show",
        venue="Old Hall",
        category="theatre",
        starts_at=datetime.now(timezone.utc) - timedelta(days=2),
        price=10,
        seats_available=10,
    )
    for key, value in overrides.items():
        setattr(event, key, value)
    db.add(event)
    db.commit()
    return event


# ---- create -------------------------------------------------------------

def test_admin_can_create_event(client, admin_headers):
    resp = client.post("/api/events", json=event_payload(), headers=admin_headers)
    assert resp.status_code == 201
    body = resp.json()
    assert body["id"] > 0
    assert body["code"] == "EVT-001"
    assert body["name"] == "Rock Night"
    assert body["venue"] == "Main Arena"
    assert body["category"] == "concert"
    assert body["price"] == "49.99"
    assert body["seats_available"] == 100


def test_regular_user_cannot_create_event(client, user_headers):
    resp = client.post("/api/events", json=event_payload(), headers=user_headers)
    assert resp.status_code == 403


def test_anonymous_cannot_create_event(client):
    assert client.post("/api/events", json=event_payload()).status_code == 401


def test_duplicate_event_code_is_rejected_with_clear_error(client, admin_headers, make_event):
    make_event(code="DUP-1")
    resp = client.post("/api/events", json=event_payload(code="dup-1"), headers=admin_headers)
    assert resp.status_code == 409
    assert "code" in resp.json()["detail"].lower()


def test_event_validation_rejects_bad_input(client, admin_headers):
    for bad in (
        {"price": "-1"},
        {"seats_available": -5},
        {"name": ""},
        {"category": ""},
        {"starts_at": "not-a-date"},
    ):
        resp = client.post("/api/events", json=event_payload(**bad), headers=admin_headers)
        assert resp.status_code == 422, bad


# ---- read ---------------------------------------------------------------

def test_list_requires_authentication(client):
    assert client.get("/api/events").status_code == 401


def test_list_returns_only_upcoming_events_soonest_first(client, user_headers, make_event, db):
    make_event(code="LATE", starts_at=future(30))
    make_event(code="SOON", starts_at=future(2))
    insert_past_event(db)
    resp = client.get("/api/events", headers=user_headers)
    assert resp.status_code == 200
    assert [e["code"] for e in resp.json()] == ["SOON", "LATE"]


def test_get_event_by_id(client, user_headers, make_event):
    event = make_event()
    resp = client.get(f"/api/events/{event['id']}", headers=user_headers)
    assert resp.status_code == 200
    assert resp.json()["code"] == "EVT-001"


def test_get_missing_event_returns_404(client, user_headers):
    assert client.get("/api/events/9999", headers=user_headers).status_code == 404


# ---- update -------------------------------------------------------------

def test_admin_can_update_event(client, admin_headers, make_event):
    event = make_event()
    resp = client.put(
        f"/api/events/{event['id']}",
        json={"name": "Rock Night II", "price": "59.00"},
        headers=admin_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "Rock Night II"
    assert resp.json()["price"] == "59.00"
    assert resp.json()["venue"] == "Main Arena"  # untouched fields survive


def test_update_may_keep_own_code(client, admin_headers, make_event):
    event = make_event(code="KEEP")
    resp = client.put(f"/api/events/{event['id']}", json={"code": "KEEP", "name": "Renamed"}, headers=admin_headers)
    assert resp.status_code == 200


def test_update_to_existing_code_is_rejected(client, admin_headers, make_event):
    make_event(code="A")
    other = make_event(code="B")
    resp = client.put(f"/api/events/{other['id']}", json={"code": "a"}, headers=admin_headers)
    assert resp.status_code == 409
    assert "code" in resp.json()["detail"].lower()


def test_regular_user_cannot_update_event(client, user_headers, make_event):
    event = make_event()
    resp = client.put(f"/api/events/{event['id']}", json={"name": "Hacked"}, headers=user_headers)
    assert resp.status_code == 403


def test_update_missing_event_returns_404(client, admin_headers):
    assert client.put("/api/events/9999", json={"name": "x"}, headers=admin_headers).status_code == 404


# ---- delete -------------------------------------------------------------

def test_admin_can_delete_event(client, admin_headers, user_headers, make_event):
    event = make_event()
    assert client.delete(f"/api/events/{event['id']}", headers=admin_headers).status_code == 204
    assert client.get(f"/api/events/{event['id']}", headers=user_headers).status_code == 404


def test_regular_user_cannot_delete_event(client, user_headers, make_event):
    event = make_event()
    assert client.delete(f"/api/events/{event['id']}", headers=user_headers).status_code == 403


def test_delete_missing_event_returns_404(client, admin_headers):
    assert client.delete("/api/events/9999", headers=admin_headers).status_code == 404


# ---- add seats ----------------------------------------------------------

def test_admin_can_add_seats(client, admin_headers, make_event):
    event = make_event(seats_available=10)
    resp = client.post(f"/api/events/{event['id']}/add-seats", json={"seats": 50}, headers=admin_headers)
    assert resp.status_code == 200
    assert resp.json()["seats_available"] == 60


def test_regular_user_cannot_add_seats(client, user_headers, make_event):
    event = make_event()
    resp = client.post(f"/api/events/{event['id']}/add-seats", json={"seats": 5}, headers=user_headers)
    assert resp.status_code == 403


def test_add_seats_rejects_non_positive_or_non_integer(client, admin_headers, make_event):
    event = make_event(seats_available=10)
    for bad in (0, -3, 1.5, "ten", None):
        resp = client.post(f"/api/events/{event['id']}/add-seats", json={"seats": bad}, headers=admin_headers)
        assert resp.status_code == 422, bad
    current = client.get(f"/api/events/{event['id']}", headers=admin_headers).json()
    assert current["seats_available"] == 10


def test_add_seats_to_missing_event_returns_404(client, admin_headers):
    assert client.post("/api/events/9999/add-seats", json={"seats": 5}, headers=admin_headers).status_code == 404
