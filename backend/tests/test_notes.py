"""Note create, list, fetch, replace, and delete-method tests."""

from __future__ import annotations

from tests.conftest import add_user, auth_header, login


def _login(client, test_engine, username):
    add_user(test_engine, username=username, password="password1")
    return login(client, username, "password1")


def test_create_note_owned_unshared(client, test_engine):
    user = _login(client, test_engine, "alex")
    response = client.post(
        "/api/notes",
        json={"title": "Hello", "body": "World"},
        headers=auth_header(user["token"]),
    )
    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Hello"
    assert body["body"] == "World"
    assert body["company_wide"] is False
    assert body["owner"]["username"] == "alex"
    assert body["version"] == 1
    assert response.headers["Location"] == f"/api/notes/{body['id']}"
    assert response.headers["ETag"] == '"1"'


def test_owned_list_hides_note_from_other_user(client, test_engine):
    owner = _login(client, test_engine, "owner")
    other = _login(client, test_engine, "other")
    created = client.post(
        "/api/notes",
        json={"title": "Mine", "body": "Body"},
        headers=auth_header(owner["token"]),
    )
    note_id = created.json()["id"]
    owned = client.get("/api/notes?scope=owned", headers=auth_header(owner["token"]))
    other_owned = client.get("/api/notes?scope=owned", headers=auth_header(other["token"]))
    assert note_id in [item["id"] for item in owned.json()["items"]]
    assert other_owned.json()["items"] == []


def test_fetch_returns_body_to_reader(client, test_engine):
    owner = _login(client, test_engine, "owner")
    created = client.post(
        "/api/notes",
        json={"title": "Hello", "body": "World"},
        headers=auth_header(owner["token"]),
    )
    fetched = client.get(
        f"/api/notes/{created.json()['id']}",
        headers=auth_header(owner["token"]),
    )
    assert fetched.status_code == 200
    assert fetched.json()["body"] == "World"


def test_replace_title_and_body(client, test_engine):
    owner = _login(client, test_engine, "owner")
    created = client.post(
        "/api/notes",
        json={"title": "Hello", "body": "World"},
        headers=auth_header(owner["token"]),
    )
    note_id = created.json()["id"]
    updated = client.put(
        f"/api/notes/{note_id}",
        json={"title": "Hi", "body": "There"},
        headers={**auth_header(owner["token"]), "If-Match": '"1"'},
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Hi"
    assert updated.json()["body"] == "There"


def test_empty_title_and_body_are_422(client, test_engine):
    owner = _login(client, test_engine, "owner")
    response = client.post(
        "/api/notes",
        json={"title": "  ", "body": ""},
        headers=auth_header(owner["token"]),
    )
    assert response.status_code == 422


def test_delete_note_is_405(client, test_engine):
    owner = _login(client, test_engine, "owner")
    created = client.post(
        "/api/notes",
        json={"title": "Hello", "body": "World"},
        headers=auth_header(owner["token"]),
    )
    deleted = client.delete(
        f"/api/notes/{created.json()['id']}",
        headers=auth_header(owner["token"]),
    )
    assert deleted.status_code == 405
    assert deleted.json()["error"]["code"] == "method_not_allowed"
