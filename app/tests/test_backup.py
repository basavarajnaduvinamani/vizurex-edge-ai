import hashlib
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from visurex_app.db import SQLiteDatabase
from visurex_app.migrations import migrate
from visurex_app.ops.backup import backup, restore, server_lock


@pytest.fixture
def data(tmp_path):
    db = SQLiteDatabase(tmp_path / "plant" / "visurex.sqlite")
    migrate(db)
    with db.transaction() as conn:
        conn.execute("INSERT INTO part (plant_id,part_no,name,plan_kind) VALUES ('p','EX-001','Example','all')")
        conn.execute("INSERT INTO lot (plant_id,lot_no,part_id,qty,kind) VALUES ('p','LOT-1',1,50,'production')")
        conn.execute("INSERT INTO piece (plant_id,lot_id,seq,call) VALUES ('p',1,1,'okay')")
    return db, tmp_path / "backup"


def _table_hashes(db):
    with db.connection() as conn:
        return {
            table: hashlib.sha256(json.dumps([tuple(row) for row in conn.execute(f"SELECT * FROM {table}")]).encode()).hexdigest()
            for table in ("lot", "piece", "part")
        }


def test_restore_roundtrip(data):
    db, target = data
    original = _table_hashes(db)
    manifest = backup(db.path, target)
    with db.transaction() as conn:
        conn.execute("INSERT INTO piece (plant_id,lot_id,seq,call) VALUES ('p',1,2,'defect')")
    assert _table_hashes(db) != original
    result = restore(db.path, target / manifest["file"])
    assert result["row_counts"]["piece"] == 1
    assert Path(result["previous"]).exists()
    assert _table_hashes(db) == original


def test_backup_while_writing(data):
    db, target = data

    def insert():
        for seq in range(2, 31):
            with db.transaction() as conn:
                conn.execute("INSERT INTO piece (plant_id,lot_id,seq,call) VALUES ('p',1,?,'okay')", (seq,))

    with ThreadPoolExecutor(max_workers=1) as task:
        worker = task.submit(insert)
        manifest = backup(db.path, target)
        worker.result()
    with sqlite3.connect(target / manifest["file"]) as conn:
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert 1 <= manifest["row_counts"]["piece"] <= 30


def test_restore_refuses_bad_hash(data):
    db, target = data
    manifest = backup(db.path, target)
    snapshot = target / manifest["file"]
    with snapshot.open("ab") as stream:
        stream.write(b"changed")
    with pytest.raises(ValueError, match="SHA-256"):
        restore(db.path, snapshot)


def test_restore_refuses_running_server(data):
    db, target = data
    manifest = backup(db.path, target)
    with server_lock(db.path), pytest.raises(ValueError, match="database open"):
        restore(db.path, target / manifest["file"])


def test_backup_rotation_keeps_14(data):
    db, target = data
    epoch = datetime(2026, 12, 1, tzinfo=timezone.utc)
    for day in range(16):
        manifest = backup(db.path, target, now=epoch + timedelta(days=day))
    assert len(list(target.glob("visurex-*.sqlite"))) == 14
    assert len(list(target.glob("visurex-*.json"))) == 14
    assert json.loads((target / "manifest.json").read_text()) == manifest


def test_disk_warning_at_80pct(data):
    db, target = data
    usage = lambda _: SimpleNamespace(used=80, total=100)
    manifest = backup(db.path, target, disk_usage=usage)
    assert manifest["disk_percent"] == 80
    assert "80% full" in manifest["warning"]
