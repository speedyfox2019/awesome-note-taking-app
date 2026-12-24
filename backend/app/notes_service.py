"""Note loading and Plan B conditional replace."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from app.errors import ApiError
from app.models import Note, NoteUserShare
from app.representations import etag_for, note_detail


def load_note(db: Session, note_id: uuid.UUID) -> Note | None:
    return db.scalar(
        select(Note)
        .options(
            selectinload(Note.owner),
            selectinload(Note.updater),
            selectinload(Note.shares).selectinload(NoteUserShare.user),
        )
        .where(Note.id == note_id)
    )


def replace_note_content(
    db: Session,
    note: Note,
    *,
    title: str,
    body: str,
    expected_version: int,
    user_id: uuid.UUID,
    current_user,
) -> tuple[Note, dict]:
    now = datetime.now(timezone.utc)
    result = db.execute(
        update(Note)
        .where(Note.id == note.id, Note.version == expected_version)
        .values(
            title=title,
            body=body,
            version=Note.version + 1,
            updated_at=now,
            updated_by=user_id,
        )
    )
    if result.rowcount == 1:
        db.flush()
        db.expire_all()
        updated = load_note(db, note.id)
        assert updated is not None
        return updated, note_detail(updated, current_user)

    db.expire_all()
    current = load_note(db, note.id)
    if current is None:
        raise ApiError(404, "not_found", "Note not found.")
    raise ApiError(
        412,
        "version_conflict",
        "This note was changed by someone else. Review the current version before saving again.",
        extra={"current": note_detail(current, current_user)},
        headers={"ETag": etag_for(current)},
    )
