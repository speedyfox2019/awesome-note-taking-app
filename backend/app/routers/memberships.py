"""Group membership resources. Admin only."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.access import create_membership, get_group, get_membership, get_user
from app.auth import get_db, parse_uuid, require_admin
from app.errors import ApiError
from app.models import GroupMembership, User
from app.representations import membership_item

router = APIRouter()


async def _optional_object_body(request: Request) -> None:
    if request.headers.get("content-length") in {None, "0"}:
        raw = await request.body()
        if not raw:
            return
    else:
        raw = await request.body()
        if not raw:
            return
    try:
        payload = await request.json()
    except Exception as exc:
        raise ApiError(422, "validation_error", "Request body must be a JSON object.") from exc
    if not isinstance(payload, dict):
        raise ApiError(422, "validation_error", "Request body must be a JSON object.")


@router.get("/api/groups/{group_id}/memberships")
def list_memberships(
    group_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    group = get_group(db, parse_uuid(group_id, not_found_message="Group not found."))
    if group is None:
        raise ApiError(404, "not_found", "Group not found.")
    memberships = list(
        db.scalars(
            select(GroupMembership)
            .options(selectinload(GroupMembership.user))
            .where(GroupMembership.group_id == group.id)
        ).all()
    )
    memberships.sort(key=lambda item: item.user.username)
    return {"items": [membership_item(item) for item in memberships]}


@router.put("/api/groups/{group_id}/memberships/{user_id}")
async def put_membership(
    group_id: str,
    user_id: str,
    request: Request,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    await _optional_object_body(request)
    group = get_group(db, parse_uuid(group_id, not_found_message="Group not found."))
    user = get_user(db, parse_uuid(user_id, not_found_message="User not found."))
    if group is None or user is None:
        raise ApiError(404, "not_found", "Group or user not found.")

    existing = get_membership(db, group_id=group.id, user_id=user.id)
    if existing is not None:
        db.refresh(existing)
        existing.user = user
        return membership_item(existing)

    membership = create_membership(db, group_id=group.id, user_id=user.id)
    db.flush()
    membership.user = user
    return JSONResponse(
        status_code=201,
        content=membership_item(membership),
        headers={"Location": f"/api/groups/{group.id}/memberships/{user.id}"},
    )


@router.delete("/api/groups/{group_id}/memberships/{user_id}")
def delete_membership(
    group_id: str,
    user_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    group = get_group(db, parse_uuid(group_id, not_found_message="Group not found."))
    user = get_user(db, parse_uuid(user_id, not_found_message="User not found."))
    if group is None or user is None:
        raise ApiError(404, "not_found", "Group or user not found.")
    existing = get_membership(db, group_id=group.id, user_id=user.id)
    if existing is not None:
        db.delete(existing)
    return Response(status_code=204)
