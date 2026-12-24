"""Pytest fixtures for Plan B model, database, and REST tests.

Tests use Postgres database `notes_test` on Compose host `db`. They do not
read or write the application database named by POSTGRES_DB / DATABASE_URL.
"""

from __future__ import annotations

from urllib.parse import urlparse, urlunparse

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.access import create_user
from app.main import create_app
from app.migrations import apply_schema
from app.models import Base
from app.passwords import hash_password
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


def truncate_all(engine: Engine) -> None:
    with engine.begin() as connection:
        for table in reversed(Base.metadata.sorted_tables):
            connection.execute(text(f'TRUNCATE TABLE "{table.name}" CASCADE'))


@pytest.fixture(scope="session")
def test_engine() -> Engine:
    test_url = ensure_test_database()
    engine = create_engine(test_url, pool_pre_ping=True)
    apply_schema(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(test_engine: Engine) -> Session:
    truncate_all(test_engine)
    factory = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
    session = factory()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture(scope="session")
def api_app(test_engine: Engine):
    return create_app(get_test_database_url(), run_bootstrap=False)


@pytest.fixture
def client(api_app, test_engine: Engine):
    truncate_all(test_engine)
    with TestClient(api_app) as test_client:
        yield test_client


def add_user(
    engine: Engine,
    *,
    username: str,
    password: str,
    role: str = "member",
    is_active: bool = True,
):
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = factory()
    try:
        user = create_user(
            session,
            username=username,
            password_hash=hash_password(password),
            role=role,
            is_active=is_active,
        )
        session.commit()
        session.refresh(user)
        session.expunge(user)
        return user
    finally:
        session.close()


def login(client: TestClient, username: str, password: str) -> dict:
    response = client.post("/api/sessions", json={"username": username, "password": password})
    assert response.status_code == 201, response.text
    return response.json()


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
