"""Session resources: create, read current, delete current."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.access import get_user_by_username
from app.auth import get_current_session, get_db, issue_session, revoke_session
from app.errors import ApiError, error_response
from app.models import Session as SessionRow
from app.passwords import verify_password_or_dummy
from app.representations import isoformat
from app.validation import require_nonempty_trimmed

router = APIRouter()


class SessionCreate(BaseModel):
    username: str | None = None
    password: str | None = None


@router.post("/api/sessions")
def create_session(payload: SessionCreate, db: Session = Depends(get_db)):
    username = require_nonempty_trimmed(payload.username, "username")
    if payload.password is None or payload.password == "":
        raise ApiError(422, "validation_error", "password is required.")

    try:
        user = get_user_by_username(db, username)
    except SQLAlchemyError:
        return error_response(503, "unavailable", "Database is unavailable.")

    password_ok = verify_password_or_dummy(payload.password, user.password_hash if user else None)
    if user is None or not password_ok or not user.is_active:
        raise ApiError(401, "invalid_credentials", "Invalid username or password.")

    row, token = issue_session(db, user)
    body = {
        "id": str(row.id),
        "token": token,
        "expires_at": isoformat(row.expires_at),
        "user": {"id": str(user.id), "username": user.username, "role": user.role},
    }
    return JSONResponse(status_code=201, content=body, headers={"Location": "/api/sessions/current"})


@router.get("/api/sessions/current")
def read_current_session(session_row: SessionRow = Depends(get_current_session)):
    user = session_row.user
    return {
        "id": str(session_row.id),
        "expires_at": isoformat(session_row.expires_at),
        "user": {"id": str(user.id), "username": user.username, "role": user.role},
    }


@router.delete("/api/sessions/current")
def delete_current_session(session_row: SessionRow = Depends(get_current_session)):
    revoke_session(session_row)
    return Response(status_code=204)
