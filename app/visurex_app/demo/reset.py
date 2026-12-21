"""Daily demo epochs and an atomic snapshot swap for fictional records."""

import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from threading import RLock
from uuid import uuid4

from ..db import SQLiteDatabase
from ..settings import Settings
from .images import write_images
from .seed import seed_demo

DEMO_LOCK = RLock()
INDIA = timezone(timedelta(hours=5, minutes=30))


def demo_day() -> date:
    return datetime.now(INDIA).date()


def reset_if_due(settings: Settings, db_path: Path, day: date) -> bool:
    if settings.mode != "demo":
        raise ValueError("Only demo databases can be reset.")
    db_path = db_path.resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with DEMO_LOCK:
        if db_path.exists():
            with closing(sqlite3.connect(db_path.as_uri() + "?mode=ro", uri=True)) as previous:
                row = previous.execute("SELECT value FROM demo_meta WHERE plant_id=? AND key='seeded_on'",
                                       (settings.plant_id,)).fetchone()
            if row and row[0] == day.isoformat():
                return False
        scratch = db_path.with_name(f".demo-{uuid4().hex}.sqlite")
        try:
            seed_demo(SQLiteDatabase(scratch), settings, day)
            with closing(sqlite3.connect(scratch)) as conn:
                conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                conn.execute("PRAGMA journal_mode=DELETE")
            write_images(db_path.parent / "images")
            scratch.replace(db_path)
        finally:
            scratch.unlink(missing_ok=True)
    return True
