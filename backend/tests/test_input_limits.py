"""Input that used to reach PostgreSQL and come back as a 500."""
from datetime import datetime, timedelta, timezone

import pytest

from app.schemas import MAX_INT

EVENT = {"code": "LIMIT-1", "name": "Limits", "venue": "Hall", "category": "concert", "price": "10.00", "seats_available": 5,
         "starts_at": (datetime.now(timezone.utc) + timedelta(days=5)).isoformat()}


@pytest.mark.parametrize("changes", [
    {"seats_available": MAX_INT + 1}, {"name": "a\x00b"}, {"code": "a\x00b"}, {"starts_at": "0001-01-01T00:00:00+05:30"},
])
def test_create_rejects_values_the_database_cannot_store(client, admin_headers, changes):
    assert client.post("/api/events", json={**EVENT, **changes}, headers=admin_headers).status_code == 422


def test_adding_seats_cannot_overflow(client, admin_headers):
    event = client.post("/api/events", json={**EVENT, "seats_available": MAX_INT}, headers=admin_headers).json()
    assert client.post(f"/api/events/{event['id']}/add-seats", json={"seats": 1}, headers=admin_headers).status_code == 422


def test_booking_total_cannot_overflow(client, admin_headers):
    event = client.post("/api/events", json={**EVENT, "price": "99999999.99", "seats_available": 1000}, headers=admin_headers).json()
    book = lambda n: client.post(f"/api/events/{event['id']}/book", json={"tickets": n}, headers=admin_headers).status_code
    assert book(101) == 422
    assert client.get(f"/api/events/{event['id']}", headers=admin_headers).json()["seats_available"] == 1000
    assert book(100) == 201


def test_search_and_ids(client, admin_headers):
    assert client.get("/api/events/search", params={"name": "a\x00b"}, headers=admin_headers).status_code == 422
    assert client.get(f"/api/events/{10**30}", headers=admin_headers).status_code == 422
    assert client.post(f"/api/bookings/{10**30}/cancel", headers=admin_headers).status_code == 422


def test_blank_name_cannot_register(client):
    body = {"name": "   ", "email": "blank@example.com", "password": "password123"}
    assert client.post("/api/auth/register", json=body).status_code == 422
