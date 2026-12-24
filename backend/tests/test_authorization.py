"""Authorization tests for notes and admin routes."""

from __future__ import annotations

from tests.conftest import add_user, auth_header, login


def _session(client, test_engine, username, role="member"):
    add_user(test_engine, username=username, password="password1", role=role)
    return login(client, username, "password1")


def test_unauthenticated_note_read_is_401(client):
    response = client.get("/api/notes/00000000-0000-0000-0000-000000000001")
    assert response.status_code == 401


def test_unreadable_note_is_404_even_when_it_exists(client, test_engine):
    owner = _session(client, test_engine, "owner")
    other = _session(client, test_engine, "other")
    created = client.post(
        "/api/notes",
        json={"title": "Secret", "body": "Body"},
        headers=auth_header(owner["token"]),
    )
    note_id = created.json()["id"]
    response = client.get(f"/api/notes/{note_id}", headers=auth_header(other["token"]))
    missing = client.get(
        "/api/notes/00000000-0000-0000-0000-000000000099",
        headers=auth_header(other["token"]),
    )
    assert response.status_code == 404
    assert missing.status_code == 404


def test_member_admin_routes_are_403(client, test_engine):
    member = _session(client, test_engine, "member")
    headers = auth_header(member["token"])
    assert client.get("/api/groups", headers=headers).status_code == 403
    assert client.post("/api/groups", json={"name": "Team A"}, headers=headers).status_code == 403
    assert (
        client.post(
            "/api/users",
            json={"username": "new", "password": "password1", "role": "member"},
            headers=headers,
        ).status_code
        == 403
    )
    assert (
        client.put(
            "/api/groups/00000000-0000-0000-0000-000000000001/memberships/00000000-0000-0000-0000-000000000002",
            json={},
            headers=headers,
        ).status_code
        == 403
    )


def test_recipient_cannot_change_shares(client, test_engine):
    owner_user = add_user(test_engine, username="owner", password="password1")
    reader_user = add_user(test_engine, username="reader", password="password1")
    owner = login(client, "owner", "password1")
    reader = login(client, "reader", "password1")
    created = client.post(
        "/api/notes",
        json={"title": "Shared", "body": "Body"},
        headers=auth_header(owner["token"]),
    )
    note_id = created.json()["id"]
    share = client.put(
        f"/api/notes/{note_id}/shares",
        json={"user_ids": [str(reader_user.id)], "company_wide": False},
        headers=auth_header(owner["token"]),
    )
    assert share.status_code == 200
    forbidden = client.put(
        f"/api/notes/{note_id}/shares",
        json={"user_ids": [], "company_wide": False},
        headers=auth_header(reader["token"]),
    )
    assert forbidden.status_code == 403
    assert owner_user.id != reader_user.id


def test_group_membership_alone_does_not_grant_note_access(client, test_engine):
    admin_user = add_user(test_engine, username="admin", password="password1", role="admin")
    owner_user = add_user(test_engine, username="owner", password="password1")
    peer_user = add_user(test_engine, username="peer", password="password1")
    admin = login(client, "admin", "password1")
    owner = login(client, "owner", "password1")
    peer = login(client, "peer", "password1")
    group = client.post("/api/groups", json={"name": "Team A"}, headers=auth_header(admin["token"]))
    group_id = group.json()["id"]
    client.put(
        f"/api/groups/{group_id}/memberships/{owner_user.id}",
        json={},
        headers=auth_header(admin["token"]),
    )
    client.put(
        f"/api/groups/{group_id}/memberships/{peer_user.id}",
        json={},
        headers=auth_header(admin["token"]),
    )
    created = client.post(
        "/api/notes",
        json={"title": "Private", "body": "Body"},
        headers=auth_header(owner["token"]),
    )
    note_id = created.json()["id"]
    listed = client.get("/api/notes?scope=shared", headers=auth_header(peer["token"]))
    fetched = client.get(f"/api/notes/{note_id}", headers=auth_header(peer["token"]))
    assert listed.status_code == 200
    assert listed.json()["items"] == []
    assert fetched.status_code == 404
    assert admin_user.role == "admin"
