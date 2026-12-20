import hashlib
import sqlite3

import pytest

from visurex_app import audit
from visurex_app.db import SQLiteDatabase
from visurex_app.migrations import migrate
from visurex_app.repository import Repository


@pytest.fixture
def db(tmp_path):
    return SQLiteDatabase(tmp_path / "plant.sqlite")


def schema_hash(db):
    with db.connection() as conn:
        rows = conn.execute("SELECT sql FROM sqlite_master WHERE sql IS NOT NULL ORDER BY name")
        return hashlib.sha256("\n".join(row[0] for row in rows).encode()).hexdigest()


def test_migrations_idempotent(db):
    migrate(db)
    before = schema_hash(db)
    migrate(db)
    assert schema_hash(db) == before


def test_wal_enabled(db):
    migrate(db)
    with db.connection() as conn:
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert conn.execute("PRAGMA busy_timeout").fetchone()[0] == 5000


@pytest.mark.parametrize("statement", ["UPDATE audit SET action='changed'", "DELETE FROM audit"])
def test_audit_append_only(db, statement):
    migrate(db)
    Repository(db, "plant-1").add_user(name="Example", role="lead", pin_hash="test hash", actor_id=None)
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        with db.transaction() as conn:
            conn.execute(statement)


def test_every_table_has_plant_id(db):
    migrate(db)
    with db.connection() as conn:
        tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
        for (table,) in tables:
            columns = conn.execute("SELECT name, \"notnull\" FROM pragma_table_info(?)", (table,))
            assert ("plant_id", 1) in [tuple(column) for column in columns], table


def test_write_and_audit_atomic(db, monkeypatch):
    migrate(db)
    original_record = audit.record

    def fail_after_audit(*args, **kwargs):
        original_record(*args, **kwargs)
        raise RuntimeError("simulated write failure")

    monkeypatch.setattr(audit, "record", fail_after_audit)
    with pytest.raises(RuntimeError, match="simulated write failure"):
        Repository(db, "plant-1").add_user(name="Example", role="lead", pin_hash="test hash", actor_id=None)
    with db.connection() as conn:
        assert conn.execute("SELECT COUNT(*) FROM user").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM audit").fetchone()[0] == 0
