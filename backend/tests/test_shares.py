"""Share resource tests."""

from __future__ import annotations

from tests.conftest import add_user, auth_header, login


def test_direct_share_allows_recipient_read_and_replace(client, test_engine):
    owner_user = add_user(test_engine, username="owner", password="password1")
    reader_user = add_user(test_engine, username="reader", password="password1")
    owner = login(client, "owner", "password1")
    reader = login(client, "reader", "password1")
    created = client.post(
        "/api/notes",
        json={"title": "Hello", "body": "World"},
        headers=auth_header(owner["token"]),
    )
    note_id = created.json()["id"]
    shared = client.put(
        f"/api/notes/{note_id}/shares/{reader_user.id}",
        json={},
        headers=auth_header(owner["token"]),
    )
    assert shared.status_code == 201
    listed = client.get("/api/notes?scope=shared", headers=auth_header(reader["token"]))
    assert [item["id"] for item in listed.json()["items"]] == [note_id]
    fetched = client.get(f"/api/notes/{note_id}", headers=auth_header(reader["token"]))
    assert fetched.status_code == 200
    updated = client.put(
        f"/api/notes/{note_id}",
        json={"title": "Edited", "body": "By reader"},
        headers={**auth_header(reader["token"]), "If-Match": fetched.headers["ETag"]},
    )
    assert updated.status_code == 200
    assert owner_user.username == "owner"


def test_company_wide_share_allows_user_without_direct_share(client, test_engine):
    add_user(test_engine, username="owner", password="password1")
    add_user(test_engine, username="other", password="password1")
    owner = login(client, "owner", "password1")
    other = login(client, "other", "password1")
    created = client.post(
        "/api/notes",
        json={"title": "Hello", "body": "World"},
        headers=auth_header(owner["token"]),
    )
    note_id = created.json()["id"]
    replaced = client.put(
        f"/api/notes/{note_id}/shares",
        json={"user_ids": [], "company_wide": True},
        headers=auth_header(owner["token"]),
    )
    assert replaced.status_code == 200
    fetched = client.get(f"/api/notes/{note_id}", headers=auth_header(other["token"]))
    listed = client.get("/api/notes?scope=shared", headers=auth_header(other["token"]))
    assert fetched.status_code == 200
    assert listed.json()["items"][0]["company_wide"] is True
    assert listed.json()["items"][0]["shared_directly"] is False


def test_removing_shares_removes_read_access(client, test_engine):
    add_user(test_engine, username="owner", password="password1")
    reader_user = add_user(test_engine, username="reader", password="password1")
    owner = login(client, "owner", "password1")
    reader = login(client, "reader", "password1")
    created = client.post(
        "/api/notes",
        json={"title": "Hello", "body": "World"},
        headers=auth_header(owner["token"]),
    )
    note_id = created.json()["id"]
    client.put(
        f"/api/notes/{note_id}/shares",
        json={"user_ids": [str(reader_user.id)], "company_wide": True},
        headers=auth_header(owner["token"]),
    )
    cleared = client.put(
        f"/api/notes/{note_id}/shares",
        json={"user_ids": [], "company_wide": False},
        headers=auth_header(owner["token"]),
    )
    assert cleared.status_code == 200
    fetched = client.get(f"/api/notes/{note_id}", headers=auth_header(reader["token"]))
    assert fetched.status_code == 404


def test_replace_share_set_and_reject_owner(client, test_engine):
    owner_user = add_user(test_engine, username="owner", password="password1")
    reader_user = add_user(test_engine, username="reader", password="password1")
    owner = login(client, "owner", "password1")
    created = client.post(
        "/api/notes",
        json={"title": "Hello", "body": "World"},
        headers=auth_header(owner["token"]),
    )
    note_id = created.json()["id"]
    replaced = client.put(
        f"/api/notes/{note_id}/shares",
        json={"user_ids": [str(reader_user.id)], "company_wide": False},
        headers=auth_header(owner["token"]),
    )
    assert replaced.status_code == 200
    assert replaced.json()["users"][0]["username"] == "reader"
    own = client.put(
        f"/api/notes/{note_id}/shares",
        json={"user_ids": [str(owner_user.id)], "company_wide": False},
        headers=auth_header(owner["token"]),
    )
    assert own.status_code == 400
    assert own.json()["error"]["code"] == "cannot_share_with_owner"


def test_single_share_put_and_delete(client, test_engine):
    add_user(test_engine, username="owner", password="password1")
    reader_user = add_user(test_engine, username="reader", password="password1")
    owner = login(client, "owner", "password1")
    created = client.post(
        "/api/notes",
        json={"title": "Hello", "body": "World"},
        headers=auth_header(owner["token"]),
    )
    note_id = created.json()["id"]
    created_share = client.put(
        f"/api/notes/{note_id}/shares/{reader_user.id}",
        json={},
        headers=auth_header(owner["token"]),
    )
    again = client.put(
        f"/api/notes/{note_id}/shares/{reader_user.id}",
        json={},
        headers=auth_header(owner["token"]),
    )
    deleted = client.delete(
        f"/api/notes/{note_id}/shares/{reader_user.id}",
        headers=auth_header(owner["token"]),
    )
    assert created_share.status_code == 201
    assert again.status_code == 200
    assert deleted.status_code == 204
