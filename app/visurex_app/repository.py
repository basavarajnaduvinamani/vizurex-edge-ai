"""Typed writes to the SQLite domain, with the audit event in the same transaction."""

from dataclasses import dataclass

from . import audit
from .db import SQLiteDatabase


@dataclass(frozen=True)
class Repository:
    db: SQLiteDatabase
    plant_id: str

    def add_user(self, *, name: str, role: str, pin_hash: str, actor_id: int | None,
                 lead_pin_hash: str | None = None, photo_sha: str | None = None) -> int:
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """INSERT INTO user (plant_id,name,role,pin_hash,lead_pin_hash,photo_sha)
                   VALUES (?,?,?,?,?,?)""",
                (self.plant_id, name, role, pin_hash, lead_pin_hash, photo_sha),
            )
            user_id = int(cursor.lastrowid)
            audit.record(conn, self.plant_id, actor_id, "add", "user", user_id, {"role": role})
        return user_id
