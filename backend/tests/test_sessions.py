"""Session resource tests."""

from __future__ import annotations

from tests.conftest import add_user, auth_header, login


def test_create_session_returns_token(client, test_engine):
    add_user(test_engine, username="alex", password="password1", role="member")
    response = client.post("/api/sessions", json={"username": "alex", "password": "password1"})
    assert response.status_code == 201
    assert response.headers["Location"] == "/api/sessions/current"
    body = response.json()
    assert body["token"]
    assert body["user"]["username"] == "alex"
    assert body["user"]["role"] == "member"
    assert "expires_at" in body


def test_wrong_password_is_generic_401(client, test_engine):
    add_user(test_engine, username="alex", password="password1")
    missing = client.post("/api/sessions", json={"username": "nobody", "password": "password1"})
    wrong = client.post("/api/sessions", json={"username": "alex", "password": "wrongpass"})
    assert missing.status_code == 401
    assert wrong.status_code == 401
    assert missing.json()["error"]["code"] == "invalid_credentials"
    assert wrong.json()["error"]["code"] == "invalid_credentials"
    assert missing.json()["error"]["message"] == wrong.json()["error"]["message"]


def test_current_session_returns_user(client, test_engine):
    add_user(test_engine, username="alex", password="password1")
    token = login(client, "alex", "password1")["token"]
    response = client.get("/api/sessions/current", headers=auth_header(token))
    assert response.status_code == 200
    assert response.json()["user"]["username"] == "alex"
    assert "token" not in response.json()


def test_missing_or_invalid_token_is_401(client):
    missing = client.get("/api/sessions/current")
    invalid = client.get("/api/sessions/current", headers=auth_header("not-a-real-token"))
    assert missing.status_code == 401
    assert invalid.status_code == 401
    assert missing.json()["error"]["code"] == "unauthenticated"


def test_delete_session_revokes_token(client, test_engine):
    add_user(test_engine, username="alex", password="password1")
    token = login(client, "alex", "password1")["token"]
    deleted = client.delete("/api/sessions/current", headers=auth_header(token))
    assert deleted.status_code == 204
    again = client.get("/api/sessions/current", headers=auth_header(token))
    assert again.status_code == 401


def test_empty_credentials_are_422(client):
    response = client.post("/api/sessions", json={"username": "", "password": ""})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_health_ok(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
