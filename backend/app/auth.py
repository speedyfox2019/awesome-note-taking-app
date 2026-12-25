"""Session issue, token hashing, and current-user resolution."""

from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.access import create_session_record, get_session_by_token_hash
from app.errors import ApiError
from app.models import Session as SessionRow
from app.models import User
from app.settings import get_session_ttl_hours


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def issue_session(db: Session, user: User) -> tuple[SessionRow, str]:
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=get_session_ttl_hours())
    row = create_session_record(
        db,
        user_id=user.id,
        token_hash=hash_token(token),
        expires_at=expires_at,
    )
    return row, token


def _bearer_token(request: Request) -> str:
    header = request.headers.get("Authorization")
    if not header:
        raise ApiError(401, "unauthenticated", "Authentication required.")
    scheme, _, value = header.partition(" ")
    if scheme.lower() != "bearer" or not value.strip():
        raise ApiError(401, "unauthenticated", "Authentication required.")
    return value.strip()


def load_current_session(db: Session, token: str) -> SessionRow:
    row = get_session_by_token_hash(db, hash_token(token))
    now = datetime.now(timezone.utc)
    if row is None or row.revoked_at is not None:
        raise ApiError(401, "unauthenticated", "Authentication required.")
    expires_at = row.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= now:
        raise ApiError(401, "unauthenticated", "Authentication required.")
    user = row.user
    if user is None or not user.is_active:
        raise ApiError(401, "unauthenticated", "Authentication required.")
    return row


def revoke_session(row: SessionRow) -> None:
    row.revoked_at = datetime.now(timezone.utc)


def get_db(request: Request):
    factory = request.app.state.session_factory
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_current_session(request: Request, db: Session = Depends(get_db)) -> SessionRow:
    return load_current_session(db, _bearer_token(request))


def get_current_user(session_row: SessionRow = Depends(get_current_session)) -> User:
    return session_row.user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise ApiError(403, "forbidden", "Admin access required.")
    return user


def parse_uuid(value: str, *, not_found_message: str = "Resource not found.") -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except ValueError as exc:
        raise ApiError(404, "not_found", not_found_message) from exc
