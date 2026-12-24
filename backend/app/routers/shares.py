"""Note share resources."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.access import create_share, get_share, get_user
from app.auth import get_current_user, get_db, parse_uuid
from app.authorization import require_note_owner, require_readable_note
from app.errors import ApiError
from app.models import NoteUserShare, User
from app.notes_service import load_note
from app.representations import share_item, share_set_body

router = APIRouter()


class ShareSetWrite(BaseModel):
    user_ids: list[str] | None = None
    company_wide: bool | None = None


async def _optional_object_body(request: Request) -> None:
    raw = await request.body()
    if not raw:
        return
    try:
        payload = await request.json()
    except Exception as exc:
        raise ApiError(422, "validation_error", "Request body must be a JSON object.") from exc
    if not isinstance(payload, dict):
        raise ApiError(422, "validation_error", "Request body must be a JSON object.")


def _readable_note(db: Session, current_user: User, note_id: str):
    return require_readable_note(
        current_user,
        load_note(db, parse_uuid(note_id, not_found_message="Note not found.")),
    )


@router.get("/api/notes/{note_id}/shares")
def read_shares(
    note_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    note = _readable_note(db, current_user, note_id)
    return share_set_body(note)


@router.put("/api/notes/{note_id}/shares")
def replace_shares(
    note_id: str,
    payload: ShareSetWrite,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    note = _readable_note(db, current_user, note_id)
    require_note_owner(current_user, note)
    if payload.user_ids is None or payload.company_wide is None:
        raise ApiError(422, "validation_error", "user_ids and company_wide are required.")

    unique_ids: list[uuid.UUID] = []
    seen: set[uuid.UUID] = set()
    for raw_id in payload.user_ids:
        try:
            user_id = uuid.UUID(str(raw_id))
        except ValueError as exc:
            raise ApiError(400, "unknown_user", "Share target user does not exist.") from exc
        if user_id in seen:
            continue
        seen.add(user_id)
        unique_ids.append(user_id)

    if note.owner_id in seen:
        raise ApiError(400, "cannot_share_with_owner", "Cannot share a note with its owner.")

    for user_id in unique_ids:
        if get_user(db, user_id) is None:
            raise ApiError(400, "unknown_user", "Share target user does not exist.")

    for share in list(note.shares):
        db.delete(share)
    db.flush()
    for user_id in unique_ids:
        create_share(db, note_id=note.id, user_id=user_id)
    note.company_wide = payload.company_wide
    db.flush()
    db.expire_all()
    loaded = load_note(db, note.id)
    assert loaded is not None
    return share_set_body(loaded)


@router.put("/api/notes/{note_id}/shares/{user_id}")
async def put_share(
    note_id: str,
    user_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _optional_object_body(request)
    note = _readable_note(db, current_user, note_id)
    require_note_owner(current_user, note)
    target_id = parse_uuid(user_id, not_found_message="User not found.")
    if target_id == note.owner_id:
        raise ApiError(400, "cannot_share_with_owner", "Cannot share a note with its owner.")
    target = get_user(db, target_id)
    if target is None:
        raise ApiError(404, "not_found", "User not found.")

    existing = get_share(db, note_id=note.id, user_id=target.id)
    if existing is not None:
        existing.user = target
        return share_item(existing)

    share = create_share(db, note_id=note.id, user_id=target.id)
    db.flush()
    share.user = target
    return JSONResponse(
        status_code=201,
        content=share_item(share),
        headers={"Location": f"/api/notes/{note.id}/shares/{target.id}"},
    )


@router.delete("/api/notes/{note_id}/shares/{user_id}")
def delete_share(
    note_id: str,
    user_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    note = _readable_note(db, current_user, note_id)
    require_note_owner(current_user, note)
    target_id = parse_uuid(user_id, not_found_message="Note not found.")
    existing = get_share(db, note_id=note.id, user_id=target_id)
    if existing is not None:
        db.delete(existing)
    return Response(status_code=204)
