"""Plan B ORM constraint, relationship, and default tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from app.access import (
    create_group,
    create_membership,
    create_note,
    create_session_record,
    create_share,
    create_user,
    get_group,
    get_membership,
    get_note,
    get_session_by_token_hash,
    get_share,
    get_user,
    get_user_by_username,
)
from app.models import GroupMembership, Note, Session, User


def test_create_read_round_trip_for_all_records(db_session):
    owner = create_user(
        db_session,
        username="owner",
        password_hash="hash-owner",
        role="member",
    )
    reader = create_user(
        db_session,
        username="reader",
        password_hash="hash-reader",
        role="member",
    )
    group = create_group(db_session, name="Team A")
    membership = create_membership(db_session, group_id=group.id, user_id=owner.id)
    note = create_note(db_session, owner_id=owner.id, title="Hello", body="World")
    share = create_share(db_session, note_id=note.id, user_id=reader.id)
    session_row = create_session_record(
        db_session,
        user_id=owner.id,
        token_hash="token-hash-1",
    )
    db_session.commit()

    assert get_user(db_session, owner.id).username == "owner"
    assert get_user_by_username(db_session, "reader").id == reader.id
    assert get_group(db_session, group.id).name == "Team A"
    loaded_membership = get_membership(db_session, group_id=group.id, user_id=owner.id)
    assert loaded_membership is not None
    assert loaded_membership.created_at == membership.created_at
    loaded_note = get_note(db_session, note.id)
    assert loaded_note is not None
    assert loaded_note.title == "Hello"
    assert loaded_note.body == "World"
    assert loaded_note.owner_id == owner.id
    assert loaded_note.updated_by == owner.id
    assert get_share(db_session, note_id=note.id, user_id=reader.id).created_at == share.created_at
    assert get_session_by_token_hash(db_session, "token-hash-1").id == session_row.id


def test_note_version_defaults_to_one(db_session):
    owner = create_user(db_session, username="writer", password_hash="hash", role="member")
    note = Note(
        owner_id=owner.id,
        title="Draft",
        body="",
        updated_by=owner.id,
    )
    db_session.add(note)
    db_session.flush()

    assert note.version == 1
    assert get_note(db_session, note.id).version == 1


def test_relationships_load_owner_memberships_and_shares(db_session):
    owner = create_user(db_session, username="owner", password_hash="hash-owner", role="admin")
    member = create_user(db_session, username="member", password_hash="hash-member", role="member")
    group = create_group(db_session, name="Team B")
    create_membership(db_session, group_id=group.id, user_id=member.id)
    note = create_note(db_session, owner_id=owner.id, title="Shared", body="Body")
    create_share(db_session, note_id=note.id, user_id=member.id)
    db_session.commit()

    db_session.expire_all()
    loaded_note = get_note(db_session, note.id)
    loaded_group = get_group(db_session, group.id)
    loaded_member = get_user(db_session, member.id)

    assert loaded_note.owner.username == "owner"
    assert loaded_note.updater.username == "owner"
    assert [share.user.username for share in loaded_note.shares] == ["member"]
    assert [item.user.username for item in loaded_group.memberships] == ["member"]
    assert [item.group.name for item in loaded_member.memberships] == ["Team B"]
    assert loaded_member.shares[0].note_id == note.id


def test_unique_username_and_group_name(db_session):
    create_user(db_session, username="alex", password_hash="hash", role="member")
    db_session.commit()
    with pytest.raises(IntegrityError):
        create_user(db_session, username="alex", password_hash="other", role="member")
    db_session.rollback()

    create_group(db_session, name="Team A")
    db_session.commit()
    with pytest.raises(IntegrityError):
        create_group(db_session, name="Team A")
    db_session.rollback()


def test_unique_session_token_hash(db_session):
    user = create_user(db_session, username="alex", password_hash="hash", role="member")
    create_session_record(db_session, user_id=user.id, token_hash="same-hash")
    db_session.commit()
    with pytest.raises(IntegrityError):
        create_session_record(db_session, user_id=user.id, token_hash="same-hash")
    db_session.rollback()


def test_role_check_constraint(db_session):
    db_session.add(User(username="bad-role", password_hash="hash", role="owner"))
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_note_title_body_emptiness_constraint(db_session):
    owner = create_user(db_session, username="owner", password_hash="hash", role="member")
    db_session.add(
        Note(owner_id=owner.id, title="   ", body="   ", updated_by=owner.id)
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_note_allows_empty_title_when_body_present(db_session):
    owner = create_user(db_session, username="owner", password_hash="hash", role="member")
    note = create_note(db_session, owner_id=owner.id, title="", body="Only body")
    db_session.commit()
    assert get_note(db_session, note.id).title == ""


def test_foreign_keys_reject_missing_parents(db_session):
    missing = "00000000-0000-0000-0000-000000000001"
    db_session.add(
        Note(
            owner_id=missing,
            title="Orphan",
            body="Body",
            updated_by=missing,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_membership_and_share_primary_keys_are_unique(db_session):
    owner = create_user(db_session, username="owner", password_hash="hash-owner", role="member")
    reader = create_user(db_session, username="reader", password_hash="hash-reader", role="member")
    group = create_group(db_session, name="Team A")
    note = create_note(db_session, owner_id=owner.id, title="Note", body="Body")
    create_membership(db_session, group_id=group.id, user_id=reader.id)
    create_share(db_session, note_id=note.id, user_id=reader.id)
    db_session.commit()

    with pytest.raises(IntegrityError):
        create_membership(db_session, group_id=group.id, user_id=reader.id)
    db_session.rollback()

    with pytest.raises(IntegrityError):
        create_share(db_session, note_id=note.id, user_id=reader.id)
    db_session.rollback()


def test_deleting_group_cascades_memberships(db_session):
    user = create_user(db_session, username="alex", password_hash="hash", role="member")
    group = create_group(db_session, name="Team A")
    create_membership(db_session, group_id=group.id, user_id=user.id)
    db_session.commit()

    db_session.delete(group)
    db_session.commit()

    assert get_membership(db_session, group_id=group.id, user_id=user.id) is None
    assert db_session.get(GroupMembership, {"group_id": group.id, "user_id": user.id}) is None


def test_session_timestamps_are_timezone_aware(db_session):
    user = create_user(db_session, username="alex", password_hash="hash", role="member")
    expires = datetime.now(timezone.utc) + timedelta(hours=12)
    row = create_session_record(
        db_session,
        user_id=user.id,
        token_hash="aware-hash",
        expires_at=expires,
    )
    db_session.commit()

    loaded = db_session.get(Session, row.id)
    assert loaded.created_at.tzinfo is not None
    assert loaded.expires_at.tzinfo is not None
    assert loaded.revoked_at is None
