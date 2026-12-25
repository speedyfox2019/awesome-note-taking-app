"""Group membership resource tests."""

from __future__ import annotations

from tests.conftest import add_user, auth_header, login


def test_admin_membership_put_get_and_repeat(client, test_engine):
    add_user(test_engine, username="admin", password="password1", role="admin")
    member = add_user(test_engine, username="alex", password="password1")
    admin = login(client, "admin", "password1")
    headers = auth_header(admin["token"])
    group = client.post("/api/groups", json={"name": "Team A"}, headers=headers)
    group_id = group.json()["id"]
    created = client.put(
        f"/api/groups/{group_id}/memberships/{member.id}",
        json={},
        headers=headers,
    )
    repeated = client.put(
        f"/api/groups/{group_id}/memberships/{member.id}",
        json={},
        headers=headers,
    )
    detail = client.get(f"/api/groups/{group_id}", headers=headers)
    listed = client.get(f"/api/groups/{group_id}/memberships", headers=headers)
    assert created.status_code == 201
    assert repeated.status_code == 200
    assert detail.json()["members"][0]["username"] == "alex"
    assert listed.json()["items"][0]["user_id"] == str(member.id)


def test_delete_membership(client, test_engine):
    add_user(test_engine, username="admin", password="password1", role="admin")
    member = add_user(test_engine, username="alex", password="password1")
    admin = login(client, "admin", "password1")
    headers = auth_header(admin["token"])
    group_id = client.post("/api/groups", json={"name": "Team A"}, headers=headers).json()["id"]
    client.put(f"/api/groups/{group_id}/memberships/{member.id}", json={}, headers=headers)
    deleted = client.delete(f"/api/groups/{group_id}/memberships/{member.id}", headers=headers)
    detail = client.get(f"/api/groups/{group_id}", headers=headers)
    assert deleted.status_code == 204
    assert detail.json()["members"] == []


def test_member_cannot_put_or_delete_membership(client, test_engine):
    add_user(test_engine, username="admin", password="password1", role="admin")
    member = add_user(test_engine, username="alex", password="password1")
    admin = login(client, "admin", "password1")
    actor = login(client, "alex", "password1")
    group_id = client.post(
        "/api/groups",
        json={"name": "Team A"},
        headers=auth_header(admin["token"]),
    ).json()["id"]
    headers = auth_header(actor["token"])
    put = client.put(f"/api/groups/{group_id}/memberships/{member.id}", json={}, headers=headers)
    delete = client.delete(f"/api/groups/{group_id}/memberships/{member.id}", headers=headers)
    assert put.status_code == 403
    assert delete.status_code == 403


def test_membership_change_does_not_alter_note_lists(client, test_engine):
    add_user(test_engine, username="admin", password="password1", role="admin")
    owner_user = add_user(test_engine, username="owner", password="password1")
    peer_user = add_user(test_engine, username="peer", password="password1")
    admin = login(client, "admin", "password1")
    owner = login(client, "owner", "password1")
    peer = login(client, "peer", "password1")
    client.post(
        "/api/notes",
        json={"title": "Private", "body": "Body"},
        headers=auth_header(owner["token"]),
    )
    before_owned = client.get("/api/notes?scope=owned", headers=auth_header(peer["token"])).json()
    before_shared = client.get("/api/notes?scope=shared", headers=auth_header(peer["token"])).json()
    group_id = client.post(
        "/api/groups",
        json={"name": "Team A"},
        headers=auth_header(admin["token"]),
    ).json()["id"]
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
    after_owned = client.get("/api/notes?scope=owned", headers=auth_header(peer["token"])).json()
    after_shared = client.get("/api/notes?scope=shared", headers=auth_header(peer["token"])).json()
    assert before_owned == after_owned
    assert before_shared == after_shared
