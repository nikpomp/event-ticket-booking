from tests.conftest import PASSWORD


def register(client, **overrides):
    body = {"name": "Alice", "email": "alice@example.com", "password": PASSWORD}
    body.update(overrides)
    return client.post("/api/auth/register", json=body)


def test_register_creates_user_without_exposing_password(client):
    resp = register(client)
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "alice@example.com"
    assert data["role"] == "user"
    assert "password" not in data and "password_hash" not in data


def test_register_rejects_duplicate_email_case_insensitively(client):
    register(client)
    resp = register(client, email="ALICE@example.com")
    assert resp.status_code == 409
    assert "already" in resp.json()["detail"].lower()


def test_register_rejects_invalid_email(client):
    assert register(client, email="not-an-email").status_code == 422


def test_register_rejects_short_password(client):
    assert register(client, password="short").status_code == 422


def test_configured_admin_email_gets_admin_role(client):
    resp = register(client, email="admin@example.com", name="Admin")
    assert resp.json()["role"] == "admin"


def test_login_returns_bearer_token(client):
    register(client)
    resp = client.post("/api/auth/login", json={"email": "alice@example.com", "password": PASSWORD})
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == "alice@example.com"


def test_login_rejects_wrong_password(client):
    register(client)
    resp = client.post("/api/auth/login", json={"email": "alice@example.com", "password": "wrong-password"})
    assert resp.status_code == 401


def test_login_rejects_unknown_user(client):
    resp = client.post("/api/auth/login", json={"email": "ghost@example.com", "password": PASSWORD})
    assert resp.status_code == 401


def test_protected_endpoint_requires_token(client):
    assert client.get("/api/auth/me").status_code == 401


def test_protected_endpoint_rejects_garbage_token(client):
    resp = client.get("/api/auth/me", headers={"Authorization": "Bearer nonsense"})
    assert resp.status_code == 401


def test_me_returns_the_logged_in_user(client, user_headers):
    resp = client.get("/api/auth/me", headers=user_headers)
    assert resp.status_code == 200
    assert resp.json()["email"] == "alice@example.com"


def test_token_of_a_deleted_user_is_rejected(client, user_headers, db):
    from sqlalchemy import delete

    from app.models import User

    db.execute(delete(User))
    db.commit()
    assert client.get("/api/auth/me", headers=user_headers).status_code == 401
