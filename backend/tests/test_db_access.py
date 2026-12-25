"""Database engine, schema, and access-helper tests."""

from __future__ import annotations

import pytest
from sqlalchemy import inspect, text

from app.access import create_note, create_user, get_note, get_user
from app.db import create_db_engine, ping
from app.migrations import apply_schema
from app.settings import get_database_url, get_test_database_url


EXPECTED_TABLES = {
    "users",
    "groups",
    "group_memberships",
    "notes",
    "note_user_shares",
    "sessions",
}


def test_settings_point_tests_at_notes_test():
    test_url = get_test_database_url()
    app_url = get_database_url()
    assert test_url.endswith("/notes_test")
    assert not app_url.endswith("/notes_test")


def test_engine_pings_notes_test(test_engine):
    ping(test_engine)
    with test_engine.connect() as connection:
        current = connection.execute(text("SELECT current_database()")).scalar()
    assert current == "notes_test"


def test_schema_contains_plan_b_tables_and_note_version(test_engine):
    inspector = inspect(test_engine)
    assert EXPECTED_TABLES.issubset(set(inspector.get_table_names()))

    note_columns = {column["name"] for column in inspector.get_columns("notes")}
    assert "version" in note_columns

    def unique_columns(table: str) -> set[tuple[str, ...]]:
        uniques = {tuple(item["column_names"]) for item in inspector.get_unique_constraints(table)}
        uniques.update(
            tuple(item["column_names"])
            for item in inspector.get_indexes(table)
            if item.get("unique")
        )
        return uniques

    assert ("username",) in unique_columns("users")
    assert ("name",) in unique_columns("groups")
    assert ("token_hash",) in unique_columns("sessions")

    note_indexes = {item["name"] for item in inspector.get_indexes("notes")}
    share_indexes = {item["name"] for item in inspector.get_indexes("note_user_shares")}
    assert "ix_notes_owner_id" in note_indexes
    assert "ix_notes_company_wide" in note_indexes
    assert "ix_note_user_shares_user_id" in share_indexes


def test_apply_schema_is_safe_to_run_twice(test_engine):
    apply_schema(test_engine)
    apply_schema(test_engine)
    inspector = inspect(test_engine)
    assert EXPECTED_TABLES.issubset(set(inspector.get_table_names()))


def test_access_helpers_create_and_read_user_and_note(db_session):
    user = create_user(
        db_session,
        username="  casey  ",
        password_hash="stored-hash",
        role="member",
    )
    note = create_note(db_session, owner_id=user.id, title="Title", body="Body")
    db_session.commit()

    loaded_user = get_user(db_session, user.id)
    loaded_note = get_note(db_session, note.id)
    assert loaded_user.username == "casey"
    assert loaded_user.password_hash == "stored-hash"
    assert loaded_user.is_active is True
    assert loaded_note.version == 1
    assert loaded_note.company_wide is False
    assert loaded_note.updated_by == user.id


def test_create_db_engine_uses_provided_url(test_engine):
    engine = create_db_engine(get_test_database_url())
    try:
        ping(engine)
    finally:
        engine.dispose()


def test_tests_do_not_use_application_database(test_engine):
    with test_engine.connect() as connection:
        current = connection.execute(text("SELECT current_database()")).scalar()
    assert current == "notes_test"
    assert current != get_database_url().rsplit("/", 1)[-1]
