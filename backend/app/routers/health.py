"""Health resource."""

from __future__ import annotations

from fastapi import APIRouter, Request
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.errors import error_response

router = APIRouter()


@router.get("/api/health")
def health(request: Request):
    factory = request.app.state.session_factory
    session = factory()
    try:
        session.execute(text("SELECT 1"))
        return {"status": "ok"}
    except SQLAlchemyError:
        return error_response(503, "unavailable", "Database is unavailable.")
    finally:
        session.close()
