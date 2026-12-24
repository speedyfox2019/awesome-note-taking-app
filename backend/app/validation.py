"""Shared request validation helpers."""

from __future__ import annotations

from app.errors import ApiError

TITLE_MAX = 200
BODY_MAX = 100_000
USERNAME_MAX = 64
GROUP_NAME_MAX = 64
PASSWORD_MIN = 8


def require_nonempty_trimmed(value: str | None, field: str) -> str:
    if value is None:
        raise ApiError(422, "validation_error", f"{field} is required.")
    trimmed = value.strip()
    if not trimmed:
        raise ApiError(422, "validation_error", f"{field} is required.")
    return trimmed


def validate_username(username: str | None) -> str:
    trimmed = require_nonempty_trimmed(username, "username")
    if len(trimmed) > USERNAME_MAX:
        raise ApiError(422, "validation_error", "username must be 1-64 characters.")
    return trimmed


def validate_group_name(name: str | None) -> str:
    trimmed = require_nonempty_trimmed(name, "name")
    if len(trimmed) > GROUP_NAME_MAX:
        raise ApiError(422, "validation_error", "name must be 1-64 characters.")
    return trimmed


def validate_password(password: str | None, *, required_min: bool = True) -> str:
    if password is None or password == "":
        raise ApiError(422, "validation_error", "password is required.")
    if required_min and len(password) < PASSWORD_MIN:
        raise ApiError(422, "validation_error", "password must be at least 8 characters.")
    return password


def validate_role(role: str | None) -> str:
    if role not in {"admin", "member"}:
        raise ApiError(422, "validation_error", "role must be admin or member.")
    return role


def validate_note_content(title: str | None, body: str | None) -> tuple[str, str]:
    if title is None or body is None:
        raise ApiError(422, "validation_error", "title and body are required.")
    if len(title) > TITLE_MAX:
        raise ApiError(422, "validation_error", "title exceeds 200 characters.")
    if len(body) > BODY_MAX:
        raise ApiError(422, "validation_error", "body exceeds 100000 characters.")
    if title.strip() == "" and body.strip() == "":
        raise ApiError(422, "validation_error", "title or body must be non-empty.")
    return title, body


def parse_if_match(header_value: str | None) -> int:
    if header_value is None or header_value.strip() == "":
        raise ApiError(428, "precondition_required", "If-Match is required.")
    raw = header_value.strip()
    if raw.startswith('"') and raw.endswith('"') and len(raw) >= 2:
        raw = raw[1:-1]
    if not raw.isdigit():
        raise ApiError(412, "version_conflict", "This note was changed by someone else. Review the current version before saving again.")
    return int(raw)
