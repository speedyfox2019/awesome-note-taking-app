"""Startup schema creation for the Plan B tables."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.engine import Engine

from app.models import Base


def apply_schema(engine: Engine) -> None:
    """Create Plan B tables, indexes, and constraints if they are absent."""
    Base.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(text("SELECT 1"))
