"""Version and approve immutable per-view recipes."""

import json
from datetime import datetime, timezone
from math import isfinite

from .. import audit
from ..auth.permissions import permits
from ..db import SQLiteDatabase


def create_recipe(db: SQLiteDatabase, plant_id: str, view_id: int, actor_id: int, *,
                  model: str, reference_ids: list[int], threshold: float, likely_threshold: float,
                  artifact_sha256: str, station_profile: str, station_id: int | None = None) -> int:
    if not isfinite(threshold) or not isfinite(likely_threshold) or likely_threshold < threshold:
        raise ValueError("Supply finite thresholds in increasing order.")
    with db.transaction() as conn:
        prior = conn.execute(
            "SELECT id,version FROM recipe WHERE plant_id=? AND view_id=? ORDER BY version DESC LIMIT 1",
            (plant_id, view_id),
        ).fetchone()
        version = prior["version"] + 1 if prior else 1
        cursor = conn.execute(
            """INSERT INTO recipe (plant_id,view_id,version,model,reference_ids_json,threshold,
               likely_threshold,artifact_sha256,station_profile,created_by,supersedes,station_id)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (plant_id, view_id, version, model, json.dumps(reference_ids), threshold, likely_threshold,
             artifact_sha256, station_profile, actor_id, prior["id"] if prior else None, station_id),
        )
        new_id = int(cursor.lastrowid)
        audit.record(conn, plant_id, actor_id, "create", "recipe", new_id, {"version": version})
        return new_id


def approve(db: SQLiteDatabase, plant_id: str, recipe_id: int, user_id: int) -> None:
    with db.transaction() as conn:
        recipe = conn.execute("SELECT * FROM recipe WHERE plant_id=? AND id=?", (plant_id, recipe_id)).fetchone()
        user = conn.execute("SELECT role FROM user WHERE plant_id=? AND id=? AND active=1",
                            (plant_id, user_id)).fetchone()
        if not recipe or not user:
            raise ValueError("Recipe or reviewer is missing.")
        if not permits(user["role"], "approve_recipe", is_author=recipe["created_by"] == user_id):
            raise PermissionError("An independent QA lead must approve the recipe.")
        if recipe["approved_at"]:
            raise ValueError("This recipe has already been approved.")
        station_passed = conn.execute(
            """SELECT trial.passed FROM station_trial trial JOIN station
               ON station.id=trial.station_id AND station.plant_id=trial.plant_id
               WHERE trial.plant_id=? AND trial.station_id=? AND trial.config_hash=station.config_hash
                 AND station.config_hash=? ORDER BY trial.id DESC LIMIT 1""",
            (plant_id, recipe["station_id"], recipe["station_profile"]),
        ).fetchone()
        if not station_passed or not station_passed["passed"]:
            raise ValueError("The recipe needs a passed re-placement trial on this station profile.")
        approved_at = datetime.now(timezone.utc).isoformat()
        conn.execute("UPDATE recipe SET approved_by=?,approved_at=? WHERE plant_id=? AND id=?",
                     (user_id, approved_at, plant_id, recipe_id))
        audit.record(conn, plant_id, user_id, "approve", "recipe", recipe_id, {"version": recipe["version"]})
