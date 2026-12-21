"""Online SQLite snapshots and offline, integrity-checked restores."""

import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from ..db import SQLiteDatabase
from ..migrations import migrate


def _manifest_path(snapshot: Path) -> Path:
    return snapshot.with_suffix(".json")


def _sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _save_json(path: Path, data: dict) -> None:
    scratch = path.with_name(f".{path.name}-{uuid4().hex}.tmp")
    try:
        scratch.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        scratch.replace(path)
    finally:
        scratch.unlink(missing_ok=True)


@contextmanager
def server_lock(db_path: Path):
    """Acquire one process-scoped lock for the server or a restore."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    path = db_path.with_suffix(".lock")
    with path.open("a+b") as stream:
        if stream.tell() == 0:
            stream.write(b"0")
            stream.flush()
        stream.seek(0)
        locking_error = "The plant server or a restore has the database open."
        if os.name == "nt":
            import msvcrt

            try:
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as error:
                raise ValueError(locking_error) from error
        else:
            import fcntl

            try:
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise ValueError(locking_error) from error
        yield


def _summary(path: Path) -> dict:
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as conn:
        if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("Database integrity check failed.")
        tables = [name for (name,) in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )]
        counts = {}
        for name in tables:
            quoted = '"' + name.replace('"', '""') + '"'
            counts[name] = conn.execute(f"SELECT COUNT(*) FROM {quoted}").fetchone()[0]
        return {"migration": conn.execute("PRAGMA user_version").fetchone()[0], "row_counts": counts}


def backup(db_path: Path, dest_dir: Path, *, now: datetime | None = None, disk_usage=shutil.disk_usage) -> dict:
    db_path = db_path.resolve()
    dest_dir = dest_dir.resolve()
    if not db_path.is_file():
        raise ValueError("The plant database does not exist.")
    now = now or datetime.now(timezone.utc)
    dest_dir.mkdir(parents=True, exist_ok=True)
    snapshot = dest_dir / f"visurex-{now:%Y%m%d-%H%M}.sqlite"
    fd, tmp_name = tempfile.mkstemp(prefix=".snapshot-", dir=dest_dir)
    os.close(fd)
    scratch = Path(tmp_name)
    try:
        with server_lock(dest_dir / ".backup-writer.sqlite"):
            if snapshot.exists():
                raise ValueError("A backup already exists for this minute.")
            with closing(sqlite3.connect(db_path.as_uri() + "?mode=ro", uri=True)) as live:
                with closing(sqlite3.connect(scratch)) as target:
                    live.backup(target)
                    target.execute("PRAGMA journal_mode=DELETE")
            summary = _summary(scratch)
            usage = disk_usage(dest_dir)
            disk_percent = 100 * usage.used / usage.total
            manifest = summary | {
                "file": snapshot.name, "sha256": _sha256(scratch), "bytes": scratch.stat().st_size,
                "at": now.isoformat(), "disk_percent": disk_percent,
                "warning": "Backup disk is at least 80% full." if disk_percent >= 80 else "",
            }
            scratch.replace(snapshot)
            _save_json(_manifest_path(snapshot), manifest)
            _save_json(dest_dir / "manifest.json", manifest)
            snapshots = sorted(dest_dir.glob("visurex-????????-????.sqlite"), reverse=True)
            for expired in snapshots[14:]:
                if _manifest_path(expired).is_file():
                    expired.unlink()
                    _manifest_path(expired).unlink()
            return manifest
    finally:
        scratch.unlink(missing_ok=True)


def restore(db_path: Path, snapshot: Path) -> dict:
    db_path, snapshot = db_path.resolve(), snapshot.resolve()
    if db_path == snapshot or not snapshot.is_file():
        raise ValueError("Choose an existing snapshot separate from the plant database.")
    with server_lock(db_path):
        manifest = json.loads(_manifest_path(snapshot).read_text(encoding="utf-8"))
        if manifest["file"] != snapshot.name or _sha256(snapshot) != manifest["sha256"]:
            raise ValueError("Backup SHA-256 does not match its manifest.")
        scratch = db_path.with_name(f".restore-{uuid4().hex}.sqlite")
        saved = None
        try:
            shutil.copyfile(snapshot, scratch)
            if _sha256(scratch) != manifest["sha256"]:
                raise ValueError("Backup changed during restore.")
            migrate(SQLiteDatabase(scratch))
            _checkpoint(scratch)
            summary = _summary(scratch)
            if db_path.exists():
                _checkpoint(db_path)
                saved = db_path.with_name(f"{db_path.name}.pre-restore-{datetime.now(timezone.utc):%Y%m%d%H%M%S%f}")
                db_path.replace(saved)
            try:
                scratch.replace(db_path)
            except OSError:
                if saved is not None:
                    saved.replace(db_path)
                raise
            return summary | {"previous": str(saved) if saved else None}
        finally:
            scratch.unlink(missing_ok=True)


def _checkpoint(path: Path) -> None:
    with closing(sqlite3.connect(path)) as conn:
        if conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()[0]:
            raise ValueError("Close all plant database connections before restoring.")
        conn.execute("PRAGMA journal_mode=DELETE")
