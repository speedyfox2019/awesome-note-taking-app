"""Note resources with Plan B version checks."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.access import create_note
from app.auth import get_current_user, get_db, parse_uuid
from app.authorization import require_readable_note
from app.errors import ApiError
from app.models import Note, NoteUserShare, User
from app.notes_service import load_note, replace_note_content
from app.representations import etag_for, note_detail, note_summary
from app.validation import parse_if_match, validate_note_content

router = APIRouter()


class NoteWrite(BaseModel):
    title: str | None = None
    body: str | None = None


def _note_query():
    return select(Note).options(
        selectinload(Note.owner),
        selectinload(Note.updater),
        selectinload(Note.shares).selectinload(NoteUserShare.user),
    )


@router.get("/api/notes")
def list_notes(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    scope: str = Query(default="owned"),
):
    if scope not in {"owned", "shared"}:
        raise ApiError(422, "validation_error", "scope must be owned or shared.")

    if scope == "owned":
        notes = list(
            db.scalars(
                _note_query().where(Note.owner_id == current_user.id).order_by(Note.updated_at.desc())
            ).all()
        )
    else:
        shared_ids = select(NoteUserShare.note_id).where(NoteUserShare.user_id == current_user.id)
        notes = list(
            db.scalars(
                _note_query()
                .where(
                    Note.owner_id != current_user.id,
                    or_(Note.company_wide.is_(True), Note.id.in_(shared_ids)),
                )
                .order_by(Note.updated_at.desc())
            ).all()
        )
    return {"items": [note_summary(note, current_user) for note in notes]}


@router.post("/api/notes")
def create_note_route(
    payload: NoteWrite,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    title, body = validate_note_content(payload.title, payload.body)
    note = create_note(db, owner_id=current_user.id, title=title, body=body)
    db.flush()
    loaded = load_note(db, note.id)
    assert loaded is not None
    return JSONResponse(
        status_code=201,
        content=note_detail(loaded, current_user),
        headers={"Location": f"/api/notes/{note.id}", "ETag": etag_for(loaded)},
    )


@router.get("/api/notes/{note_id}")
def read_note(
    note_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    note = require_readable_note(
        current_user,
        load_note(db, parse_uuid(note_id, not_found_message="Note not found.")),
    )
    return JSONResponse(content=note_detail(note, current_user), headers={"ETag": etag_for(note)})


@router.put("/api/notes/{note_id}")
def replace_note(
    note_id: str,
    payload: NoteWrite,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    note = require_readable_note(
        current_user,
        load_note(db, parse_uuid(note_id, not_found_message="Note not found.")),
    )
    title, body = validate_note_content(payload.title, payload.body)
    expected_version = parse_if_match(request.headers.get("If-Match"))
    updated, detail = replace_note_content(
        db,
        note,
        title=title,
        body=body,
        expected_version=expected_version,
        user_id=current_user.id,
        current_user=current_user,
    )
    return JSONResponse(content=detail, headers={"ETag": etag_for(updated)})


@router.delete("/api/notes/{note_id}")
def delete_note(note_id: str, current_user: User = Depends(get_current_user)):
    parse_uuid(note_id, not_found_message="Note not found.")
    raise ApiError(405, "method_not_allowed", "Note deletion is not allowed.")
