"""FastAPI application entry for the Plan B REST API."""

from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.bootstrap import bootstrap_admin
from app.db import create_db_engine, ping
from app.errors import ApiError, error_response
from app.migrations import apply_schema
from app.routers import groups, health, memberships, notes, sessions, shares, users
from app.settings import get_cors_origins, get_database_url

logger = logging.getLogger(__name__)


def wait_for_database(engine, attempts: int = 30, delay_seconds: float = 1.0) -> None:
    last_error: Exception | None = None
    for _ in range(attempts):
        try:
            ping(engine)
            return
        except OperationalError as exc:
            last_error = exc
            time.sleep(delay_seconds)
    raise RuntimeError("Postgres did not become reachable") from last_error


def create_app(database_url: str | None = None, *, run_bootstrap: bool = True) -> FastAPI:
    url = database_url or get_database_url()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine = create_db_engine(url)
        wait_for_database(engine)
        apply_schema(engine)
        factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
        session = factory()
        try:
            if run_bootstrap:
                bootstrap_admin(session)
        except Exception:
            session.rollback()
            session.close()
            engine.dispose()
            raise
        else:
            session.close()
        app.state.engine = engine
        app.state.session_factory = factory
        yield
        engine.dispose()

    app = FastAPI(title="Shared note-taking API", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_cors_origins(),
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "If-Match"],
        expose_headers=["ETag"],
        allow_credentials=False,
    )

    @app.exception_handler(ApiError)
    async def api_error_handler(_: Request, exc: ApiError):
        return error_response(
            exc.status_code,
            exc.code,
            exc.message,
            details=exc.details,
            extra=exc.extra,
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_handler(_: Request, exc: RequestValidationError):
        return error_response(
            422,
            "validation_error",
            "Request validation failed.",
            details=exc.errors(),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_handler(_: Request, exc: StarletteHTTPException):
        if exc.status_code == 405:
            return error_response(405, "method_not_allowed", "Method not allowed.")
        if exc.status_code == 404:
            return error_response(404, "not_found", "Resource not found.")
        return error_response(exc.status_code, "http_error", str(exc.detail))

    @app.exception_handler(OperationalError)
    async def db_operational_handler(_: Request, __: OperationalError):
        return error_response(503, "unavailable", "Database is unavailable.")

    @app.exception_handler(SQLAlchemyError)
    async def db_handler(_: Request, exc: SQLAlchemyError):
        logger.exception("Database error: %s", exc)
        return error_response(500, "internal_error", "Unexpected server error.")

    @app.exception_handler(Exception)
    async def unhandled_handler(_: Request, exc: Exception):
        logger.exception("Unhandled error: %s", exc)
        return error_response(500, "internal_error", "Unexpected server error.")

    app.include_router(health.router)
    app.include_router(sessions.router)
    app.include_router(users.router)
    app.include_router(groups.router)
    app.include_router(memberships.router)
    app.include_router(notes.router)
    app.include_router(shares.router)
    return app


app = create_app()
