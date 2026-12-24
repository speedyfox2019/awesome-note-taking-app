"""Pytest fixtures for Plan B model and database-access tests.

Tests use Postgres database `notes_test` on Compose host `db`. They do not
read or write the application database named by POSTGRES_DB / DATABASE_URL.
"""

from __future__ import annotations

from urllib.parse import urlparse, urlunparse

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.migrations import apply_schema
from app.models import Base
from app.settings import get_database_url, get_test_database_url


def _admin_url(database_url: str) -> str:
    parsed = urlparse(database_url)
    return urlunparse(parsed._replace(path="/postgres"))


def ensure_test_database() -> str:
    app_url = get_database_url()
    test_url = get_test_database_url()
    test_name = urlparse(test_url).path.lstrip("/")
    if test_name != "notes_test":
        raise RuntimeError(f"Tests must use database notes_test, not {test_name!r}")

    admin_engine = create_engine(_admin_url(app_url), isolation_level="AUTOCOMMIT")
    try:
        with admin_engine.connect() as connection:
            exists = connection.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": "notes_test"},
            ).scalar()
            if not exists:
                connection.execute(text("CREATE DATABASE notes_test"))
    finally:
        admin_engine.dispose()
    return test_url


@pytest.fixture(scope="session")
def test_engine() -> Engine:
    test_url = ensure_test_database()
    engine = create_engine(test_url, pool_pre_ping=True)
    apply_schema(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(test_engine: Engine) -> Session:
    with test_engine.begin() as connection:
        for table in reversed(Base.metadata.sorted_tables):
            connection.execute(text(f'TRUNCATE TABLE "{table.name}" CASCADE'))

    factory = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
    session = factory()
    try:
        yield session
    finally:
        session.rollback()
        session.close()
