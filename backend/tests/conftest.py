"""Shared fixtures. Tests run against a real PostgreSQL database (never in-memory)."""
import os

# Must be set before the app (and its cached settings/engine) is imported.
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://tickets:tickets@localhost:5432/ticketing_test",
)
os.environ["ADMIN_EMAILS"] = "admin@example.com"
os.environ["JWT_SECRET"] = "test-secret-key-that-is-at-least-32-bytes-long"

from datetime import datetime, timedelta, timezone  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402

PASSWORD = "correct-horse-1"


@pytest.fixture(scope="session", autouse=True)
def _schema():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def _clean_tables():
    yield
    with engine.begin() as conn:
        names = ", ".join(f'"{t.name}"' for t in Base.metadata.sorted_tables)
        if names:
            conn.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def _auth_headers(client: TestClient, email: str, name: str = "Test User") -> dict:
    client.post("/api/auth/register", json={"name": name, "email": email, "password": PASSWORD})
    resp = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture
def admin_headers(client):
    return _auth_headers(client, "admin@example.com", "Admin")


@pytest.fixture
def user_headers(client):
    return _auth_headers(client, "alice@example.com", "Alice")


@pytest.fixture
def other_user_headers(client):
    return _auth_headers(client, "bob@example.com", "Bob")


def future(days: float = 7) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


def past(days: float = 1) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


def event_payload(**overrides) -> dict:
    payload = {
        "code": "EVT-001",
        "name": "Rock Night",
        "venue": "Main Arena",
        "category": "concert",
        "starts_at": future(7),
        "price": "49.99",
        "seats_available": 100,
    }
    payload.update(overrides)
    return payload


@pytest.fixture
def make_event(client, admin_headers):
    """Create an event through the API as admin and return its JSON."""

    def _make(**overrides):
        resp = client.post("/api/events", json=event_payload(**overrides), headers=admin_headers)
        assert resp.status_code == 201, resp.text
        return resp.json()

    return _make
