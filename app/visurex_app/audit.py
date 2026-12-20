"""Record a scoped audit event within the caller's transaction."""

import json
import sqlite3
from datetime import datetime, timezone
from typing import Mapping


def record(conn: sqlite3.Connection, plant_id: str, user_id: int | None,
           action: str, entity: str, entity_id: int | None,
           details: Mapping[str, object]) -> None:
    if not conn.in_transaction:
        raise RuntimeError("Audit records require an active transaction")
    conn.execute(
        """INSERT INTO audit (plant_id,at,user_id,action,entity,entity_id,detail_json)
           VALUES (?,?,?,?,?,?,?)""",
        (plant_id, datetime.now(timezone.utc).isoformat(), user_id,
         action, entity, entity_id, json.dumps(dict(details), sort_keys=True)),
    )
