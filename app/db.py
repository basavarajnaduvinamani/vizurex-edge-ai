"""Versioned SQLite store for isolated, disposable demo sessions."""
import json
import os
import sqlite3
import tempfile
from contextlib import contextmanager
from pathlib import Path

from .seed import sample_history, seed
from .visurex_app.demo.reset import demo_day

MIGRATION = "CREATE TABLE IF NOT EXISTS demo (id TEXT PRIMARY KEY, state TEXT NOT NULL)"


@contextmanager
def session(session_id, write=False):
    path = Path(os.environ.get("VISUREX_DB", str(Path(tempfile.gettempdir()) / "visurex-demo-v1.sqlite")))
    with sqlite3.connect(path, timeout=10) as conn:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute(MIGRATION)
        if write:
            conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT state FROM demo WHERE id=?", (session_id,)).fetchone()
        state = json.loads(row[0]) if row else seed()
        for key, ncr in state["ncrs"].items():
            ncr.setdefault("history", sample_history(key, demo_day()))
        yield state
        if write:
            conn.execute("INSERT OR REPLACE INTO demo VALUES (?, ?)", (session_id, json.dumps(state)))
