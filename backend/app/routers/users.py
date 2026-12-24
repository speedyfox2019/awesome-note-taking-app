"""User resources."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.access import create_user, get_user
from app.auth import get_current_user, get_db, parse_uuid, require_admin
from app.errors import ApiError
from app.models import User
from app.passwords import hash_password
from app.representations import admin_user_item, member_directory_item
from app.validation import validate_password, validate_role, validate_username

router = APIRouter()


class UserCreate(BaseModel):
    username: str | None = None
    password: str | None = None
    role: str | None = None


@router.get("/api/users")
def list_users(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    users = list(db.scalars(select(User).order_by(User.username)).all())
    if current_user.role == "admin":
        return {"items": [admin_user_item(db, user) for user in users]}
    items = [
        member_directory_item(user)
        for user in users
        if user.is_active and user.id != current_user.id
    ]
    return {"items": items}


@router.post("/api/users")
def create_user_route(
    payload: UserCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    username = validate_username(payload.username)
    password = validate_password(payload.password)
    role = validate_role(payload.role)
    try:
        user = create_user(db, username=username, password_hash=hash_password(password), role=role)
        db.flush()
    except IntegrityError as exc:
        raise ApiError(409, "username_taken", "Username is already taken.") from exc
    except ValueError as exc:
        raise ApiError(422, "validation_error", str(exc)) from exc
    body = {
        "id": str(user.id),
        "username": user.username,
        "role": user.role,
        "group_ids": [],
    }
    return JSONResponse(
        status_code=201,
        content=body,
        headers={"Location": f"/api/users/{user.id}"},
    )


@router.get("/api/users/{user_id}")
def read_user(
    user_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    user = get_user(db, parse_uuid(user_id))
    if user is None:
        raise ApiError(404, "not_found", "User not found.")
    return admin_user_item(db, user)
