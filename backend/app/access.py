"""Create and read helpers for Plan B records."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Group, GroupMembership, Note, NoteUserShare, Session as SessionRow, User


def _trim_required(value: str, field: str, max_length: int) -> str:
    trimmed = value.strip()
    if not trimmed:
        raise ValueError(f"{field} must be non-empty after trim")
    if len(trimmed) > max_length:
        raise ValueError(f"{field} exceeds {max_length} characters")
    return trimmed


def create_user(
    session: Session,
    *,
    username: str,
    password_hash: str,
    role: str = "member",
    is_active: bool = True,
) -> User:
    user = User(
        username=_trim_required(username, "username", 64),
        password_hash=password_hash,
        role=role,
        is_active=is_active,
    )
    session.add(user)
    session.flush()
    return user


def get_user(session: Session, user_id: uuid.UUID) -> User | None:
    return session.get(User, user_id)


def get_user_by_username(session: Session, username: str) -> User | None:
    return session.scalar(select(User).where(User.username == username.strip()))


def create_group(session: Session, *, name: str) -> Group:
    group = Group(name=_trim_required(name, "name", 64))
    session.add(group)
    session.flush()
    return group


def get_group(session: Session, group_id: uuid.UUID) -> Group | None:
    return session.get(Group, group_id)


def get_group_by_name(session: Session, name: str) -> Group | None:
    return session.scalar(select(Group).where(Group.name == name.strip()))


def create_membership(session: Session, *, group_id: uuid.UUID, user_id: uuid.UUID) -> GroupMembership:
    membership = GroupMembership(group_id=group_id, user_id=user_id)
    session.add(membership)
    session.flush()
    return membership


def get_membership(
    session: Session, *, group_id: uuid.UUID, user_id: uuid.UUID
) -> GroupMembership | None:
    return session.get(GroupMembership, {"group_id": group_id, "user_id": user_id})


def create_note(
    session: Session,
    *,
    owner_id: uuid.UUID,
    title: str,
    body: str,
    company_wide: bool = False,
) -> Note:
    now = datetime.now(timezone.utc)
    note = Note(
        owner_id=owner_id,
        title=title,
        body=body,
        company_wide=company_wide,
        version=1,
        created_at=now,
        updated_at=now,
        updated_by=owner_id,
    )
    session.add(note)
    session.flush()
    return note


def get_note(session: Session, note_id: uuid.UUID) -> Note | None:
    return session.get(Note, note_id)


def create_share(session: Session, *, note_id: uuid.UUID, user_id: uuid.UUID) -> NoteUserShare:
    share = NoteUserShare(note_id=note_id, user_id=user_id)
    session.add(share)
    session.flush()
    return share


def get_share(session: Session, *, note_id: uuid.UUID, user_id: uuid.UUID) -> NoteUserShare | None:
    return session.get(NoteUserShare, {"note_id": note_id, "user_id": user_id})


def create_session_record(
    session: Session,
    *,
    user_id: uuid.UUID,
    token_hash: str,
    expires_at: datetime | None = None,
) -> SessionRow:
    row = SessionRow(
        user_id=user_id,
        token_hash=token_hash,
        expires_at=expires_at or (datetime.now(timezone.utc) + timedelta(hours=12)),
    )
    session.add(row)
    session.flush()
    return row


def get_session_record(session: Session, session_id: uuid.UUID) -> SessionRow | None:
    return session.get(SessionRow, session_id)


def get_session_by_token_hash(session: Session, token_hash: str) -> SessionRow | None:
    return session.scalar(select(SessionRow).where(SessionRow.token_hash == token_hash))
