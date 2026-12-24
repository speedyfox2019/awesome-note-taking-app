"""Note read, write, and share authorization helpers."""

from __future__ import annotations

from app.errors import ApiError
from app.models import Note, User


def can_read_note(user: User, note: Note) -> bool:
    if note.owner_id == user.id:
        return True
    if note.company_wide:
        return True
    return any(share.user_id == user.id for share in note.shares)


def require_readable_note(user: User, note: Note | None) -> Note:
    if note is None or not can_read_note(user, note):
        raise ApiError(404, "not_found", "Note not found.")
    return note


def require_note_owner(user: User, note: Note) -> None:
    if note.owner_id != user.id:
        raise ApiError(403, "forbidden", "Only the note owner can change sharing.")
