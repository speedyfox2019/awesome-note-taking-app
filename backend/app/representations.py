"""JSON representations for REST resources."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models import Group, GroupMembership, Note, NoteUserShare, User


def isoformat(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def user_ref(user: User) -> dict[str, str]:
    return {"id": str(user.id), "username": user.username}


def share_set_body(note: Note) -> dict[str, Any]:
    users = sorted(note.shares, key=lambda share: share.user.username)
    return {
        "company_wide": note.company_wide,
        "users": [user_ref(share.user) for share in users],
    }


def note_summary(note: Note, current_user: User) -> dict[str, Any]:
    shared_directly = any(share.user_id == current_user.id for share in note.shares)
    if note.owner_id == current_user.id:
        shared_directly = False
    return {
        "id": str(note.id),
        "title": note.title,
        "owner": user_ref(note.owner),
        "company_wide": note.company_wide,
        "shared_directly": shared_directly,
        "updated_at": isoformat(note.updated_at),
        "updated_by": user_ref(note.updater),
        "version": note.version,
    }


def note_detail(note: Note, current_user: User) -> dict[str, Any]:
    body = note_summary(note, current_user)
    body.update(
        {
            "body": note.body,
            "created_at": isoformat(note.created_at),
            "shares": share_set_body(note),
        }
    )
    return body


def etag_for(note: Note) -> str:
    return f'"{note.version}"'


def member_directory_item(user: User) -> dict[str, str]:
    return {"id": str(user.id), "username": user.username}


def admin_user_item(session: Session, user: User) -> dict[str, Any]:
    group_ids = [
        str(row.group_id)
        for row in session.query(GroupMembership)
        .filter(GroupMembership.user_id == user.id)
        .all()
    ]
    group_ids.sort()
    return {
        "id": str(user.id),
        "username": user.username,
        "role": user.role,
        "group_ids": group_ids,
    }


def group_list_item(group: Group) -> dict[str, Any]:
    return {
        "id": str(group.id),
        "name": group.name,
        "member_count": len(group.memberships),
        "created_at": isoformat(group.created_at),
    }


def group_detail(group: Group) -> dict[str, Any]:
    members = sorted(group.memberships, key=lambda item: item.user.username)
    return {
        "id": str(group.id),
        "name": group.name,
        "created_at": isoformat(group.created_at),
        "members": [user_ref(item.user) for item in members],
    }


def membership_item(membership: GroupMembership) -> dict[str, Any]:
    return {
        "group_id": str(membership.group_id),
        "user_id": str(membership.user_id),
        "username": membership.user.username,
        "created_at": isoformat(membership.created_at),
    }


def share_item(share: NoteUserShare) -> dict[str, Any]:
    return {
        "note_id": str(share.note_id),
        "user_id": str(share.user_id),
        "username": share.user.username,
        "created_at": isoformat(share.created_at),
    }
