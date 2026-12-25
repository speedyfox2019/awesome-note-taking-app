"""Plan B note update contract tests."""

from __future__ import annotations

from tests.conftest import add_user, auth_header, login


def _owned_note(client, test_engine):
    add_user(test_engine, username="owner", password="password1")
    owner = login(client, "owner", "password1")
    created = client.post(
        "/api/notes",
        json={"title": "Hello", "body": "World"},
        headers=auth_header(owner["token"]),
    )
    return owner, created


def test_create_and_fetch_return_version_and_etag(client, test_engine):
    owner, created = _owned_note(client, test_engine)
    fetched = client.get(
        f"/api/notes/{created.json()['id']}",
        headers=auth_header(owner["token"]),
    )
    assert created.json()["version"] == 1
    assert created.headers["ETag"] == '"1"'
    assert fetched.json()["version"] == 1
    assert fetched.headers["ETag"] == '"1"'


def test_matching_if_match_increments_version(client, test_engine):
    owner, created = _owned_note(client, test_engine)
    updated = client.put(
        f"/api/notes/{created.json()['id']}",
        json={"title": "Hi", "body": "There"},
        headers={**auth_header(owner["token"]), "If-Match": '"1"'},
    )
    assert updated.status_code == 200
    assert updated.json()["version"] == 2
    assert updated.headers["ETag"] == '"2"'


def test_stale_if_match_returns_412_with_current(client, test_engine):
    owner, created = _owned_note(client, test_engine)
    note_id = created.json()["id"]
    client.put(
        f"/api/notes/{note_id}",
        json={"title": "First", "body": "Save"},
        headers={**auth_header(owner["token"]), "If-Match": '"1"'},
    )
    stale = client.put(
        f"/api/notes/{note_id}",
        json={"title": "Stale", "body": "Save"},
        headers={**auth_header(owner["token"]), "If-Match": '"1"'},
    )
    assert stale.status_code == 412
    body = stale.json()
    assert body["error"]["code"] == "version_conflict"
    assert body["current"]["version"] == 2
    assert body["current"]["title"] == "First"
    assert stale.headers["ETag"] == '"2"'


def test_missing_if_match_returns_428(client, test_engine):
    owner, created = _owned_note(client, test_engine)
    response = client.put(
        f"/api/notes/{created.json()['id']}",
        json={"title": "Hi", "body": "There"},
        headers=auth_header(owner["token"]),
    )
    assert response.status_code == 428
    assert response.json()["error"]["code"] == "precondition_required"


def test_share_change_does_not_increment_version(client, test_engine):
    owner, created = _owned_note(client, test_engine)
    reader = add_user(test_engine, username="reader", password="password1")
    note_id = created.json()["id"]
    client.put(
        f"/api/notes/{note_id}/shares/{reader.id}",
        json={},
        headers=auth_header(owner["token"]),
    )
    fetched = client.get(f"/api/notes/{note_id}", headers=auth_header(owner["token"]))
    assert fetched.json()["version"] == 1
    assert fetched.headers["ETag"] == '"1"'


def test_two_replaces_at_same_version_yield_one_success_and_one_conflict(client, test_engine):
    owner, created = _owned_note(client, test_engine)
    note_id = created.json()["id"]
    headers = {**auth_header(owner["token"]), "If-Match": '"1"'}
    first = client.put(f"/api/notes/{note_id}", json={"title": "A", "body": "One"}, headers=headers)
    second = client.put(f"/api/notes/{note_id}", json={"title": "B", "body": "Two"}, headers=headers)
    statuses = sorted([first.status_code, second.status_code])
    assert statuses == [200, 412]
    winner = first if first.status_code == 200 else second
    loser = second if first.status_code == 200 else first
    assert winner.json()["version"] == 2
    assert loser.json()["current"]["version"] == 2
