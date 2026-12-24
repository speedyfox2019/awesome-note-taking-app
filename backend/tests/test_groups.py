"""Group resource tests."""

from __future__ import annotations

from tests.conftest import add_user, auth_header, login


def test_admin_can_create_and_list_groups(client, test_engine):
    add_user(test_engine, username="admin", password="password1", role="admin")
    admin = login(client, "admin", "password1")
    created = client.post(
        "/api/groups",
        json={"name": "Team A"},
        headers=auth_header(admin["token"]),
    )
    listed = client.get("/api/groups", headers=auth_header(admin["token"]))
    assert created.status_code == 201
    assert created.json()["name"] == "Team A"
    assert created.json()["member_count"] == 0
    assert listed.status_code == 200
    assert listed.json()["items"][0]["name"] == "Team A"


def test_duplicate_group_name_is_409(client, test_engine):
    add_user(test_engine, username="admin", password="password1", role="admin")
    admin = login(client, "admin", "password1")
    headers = auth_header(admin["token"])
    assert client.post("/api/groups", json={"name": "Team A"}, headers=headers).status_code == 201
    duplicate = client.post("/api/groups", json={"name": "Team A"}, headers=headers)
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "group_name_taken"


def test_member_cannot_create_or_list_groups(client, test_engine):
    add_user(test_engine, username="member", password="password1", role="member")
    member = login(client, "member", "password1")
    headers = auth_header(member["token"])
    assert client.post("/api/groups", json={"name": "Team A"}, headers=headers).status_code == 403
    assert client.get("/api/groups", headers=headers).status_code == 403
