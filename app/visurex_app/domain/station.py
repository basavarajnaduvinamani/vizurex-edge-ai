"""Verify a station profile and suspend affected recipe usage on drift."""

import hashlib
import json

from .. import audit

SETTINGS_CHANGED = "Camera settings changed"


def config_hash(*, camera_serial: str, exposure: float, wb: float, focus: float, light_id: str,
                jig_ids: list[str], profile_version: int) -> str:
    canonical = (
        camera_serial.strip(), round(exposure, 4), round(wb, 4), round(focus, 4),
        light_id.strip(), sorted(set(jig_ids)), profile_version,
    )
    return hashlib.sha256(json.dumps(canonical, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()


def verify_station(conn, plant_id, station_id, observed_hash, actor_id):
    station = conn.execute("SELECT config_hash FROM station WHERE plant_id=? AND id=?",
                           (plant_id, station_id)).fetchone()
    if station is None:
        raise ValueError("Station not found.")
    if station["config_hash"] == observed_hash:
        return True
    affected = conn.execute("SELECT id FROM recipe WHERE plant_id=? AND station_id=?",
                            (plant_id, station_id)).fetchall()
    conn.executemany(
        """INSERT INTO recipe_station_status (plant_id,recipe_id,reason) VALUES (?,?,?)
           ON CONFLICT(plant_id,recipe_id) DO UPDATE SET reason=excluded.reason""",
        [(plant_id, row["id"], SETTINGS_CHANGED) for row in affected],
    )
    audit.record(conn, plant_id, actor_id, "station_settings_changed", "station", station_id,
                 {"reason": SETTINGS_CHANGED, "affected_recipes": len(affected)})
    return False
