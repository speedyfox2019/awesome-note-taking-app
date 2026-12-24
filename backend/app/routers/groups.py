"""Group resources. Admin only."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.access import create_group, get_group
from app.auth import get_db, parse_uuid, require_admin
from app.errors import ApiError
from app.models import Group, GroupMembership, User
from app.representations import group_detail, group_list_item
from app.validation import validate_group_name

router = APIRouter()


class GroupWrite(BaseModel):
    name: str | None = None


def _load_group(db: Session, group_id: str) -> Group:
    group = db.scalar(
        select(Group)
        .options(selectinload(Group.memberships).selectinload(GroupMembership.user))
        .where(Group.id == parse_uuid(group_id, not_found_message="Group not found."))
    )
    if group is None:
        raise ApiError(404, "not_found", "Group not found.")
    return group


@router.get("/api/groups")
def list_groups(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    groups = list(
        db.scalars(
            select(Group)
            .options(selectinload(Group.memberships))
            .order_by(Group.name)
        ).all()
    )
    return {"items": [group_list_item(group) for group in groups]}


@router.post("/api/groups")
def create_group_route(
    payload: GroupWrite,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    name = validate_group_name(payload.name)
    try:
        group = create_group(db, name=name)
        db.flush()
    except IntegrityError as exc:
        raise ApiError(409, "group_name_taken", "Group name is already taken.") from exc
    except ValueError as exc:
        raise ApiError(422, "validation_error", str(exc)) from exc
    body = {
        "id": str(group.id),
        "name": group.name,
        "member_count": 0,
        "created_at": group_list_item(group)["created_at"],
    }
    return JSONResponse(
        status_code=201,
        content=body,
        headers={"Location": f"/api/groups/{group.id}"},
    )


@router.get("/api/groups/{group_id}")
def read_group(
    group_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    return group_detail(_load_group(db, group_id))


@router.put("/api/groups/{group_id}")
def replace_group(
    group_id: str,
    payload: GroupWrite,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    group = _load_group(db, group_id)
    name = validate_group_name(payload.name)
    group.name = name
    try:
        db.flush()
    except IntegrityError as exc:
        raise ApiError(409, "group_name_taken", "Group name is already taken.") from exc
    return group_detail(_load_group(db, group_id))
