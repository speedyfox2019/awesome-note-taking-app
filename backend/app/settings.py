"""Environment-backed settings for the backend."""

from __future__ import annotations

import os
from urllib.parse import urlparse, urlunparse


def _require(name: str) -> str:
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def get_database_url() -> str:
    return _require("DATABASE_URL")


def get_test_database_url() -> str:
    explicit = os.environ.get("TEST_DATABASE_URL")
    if explicit:
        return explicit
    parsed = urlparse(get_database_url())
    return urlunparse(parsed._replace(path="/notes_test"))


def get_app_plan() -> str:
    return os.environ.get("APP_PLAN", "B")


def get_session_ttl_hours() -> int:
    raw = os.environ.get("SESSION_TTL_HOURS", "12")
    try:
        hours = int(raw)
    except ValueError as exc:
        raise RuntimeError("SESSION_TTL_HOURS must be an integer") from exc
    if hours <= 0:
        raise RuntimeError("SESSION_TTL_HOURS must be positive")
    return hours


def get_cors_origins() -> list[str]:
    raw = os.environ.get("CORS_ORIGINS", "http://localhost:3000")
    origins = [item.strip() for item in raw.split(",") if item.strip()]
    if not origins:
        raise RuntimeError("CORS_ORIGINS must name at least one origin")
    return origins


def get_bootstrap_admin_username() -> str | None:
    value = os.environ.get("BOOTSTRAP_ADMIN_USERNAME")
    if value is None:
        return None
    trimmed = value.strip()
    return trimmed or None


def get_bootstrap_admin_password() -> str | None:
    value = os.environ.get("BOOTSTRAP_ADMIN_PASSWORD")
    if value is None or value == "":
        return None
    return value
