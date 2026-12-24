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
