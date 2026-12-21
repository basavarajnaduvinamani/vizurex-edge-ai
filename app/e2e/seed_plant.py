"""Seed only the isolated Playwright database before launching the plant server."""

import sys
import json

from visurex_app.auth.pins import hash_pin
from visurex_app.db import SQLiteDatabase
from visurex_app.migrations import migrate
from visurex_app.repository import Repository
from visurex_app.settings import Settings

settings = Settings.from_env(mode="plant")
database = SQLiteDatabase(settings.data_dir / "visurex.sqlite")
migrate(database)
repository = Repository(database, settings.plant_id)
repository.add_user(name="Example inspector", role="inspector", pin_hash=hash_pin("2415"), actor_id=None)
repository.add_user(name="Example lead", role="lead", pin_hash=hash_pin("5124"),
                    lead_pin_hash=hash_pin("245163", digits=6), actor_id=None)
repository.add_user(name="Bench inspector", role="inspector", pin_hash=hash_pin("4125"), actor_id=None)

if "--decision" in sys.argv:
    with database.transaction() as conn:
        plant = settings.plant_id
        part = conn.execute(
            """INSERT INTO part (plant_id,part_no,name,plan_kind,sample_n,accept_ac)
               VALUES (?,?,?,'sample',4,1)""", (plant, "DEC-001", "Decision fixture"),
        ).lastrowid
        lot = conn.execute(
            """INSERT INTO lot (plant_id,lot_no,part_id,qty,kind) VALUES (?,?,?,100,'incoming')""",
            (plant, "LOT-DECISION", part),
        ).lastrowid
        conn.executemany(
            "INSERT INTO piece (plant_id,lot_id,seq,call) VALUES (?,?,?,?)",
            [(plant, lot, seq, "defect" if seq <= 2 else "okay") for seq in range(1, 5)],
        )
        check = conn.execute(
            "INSERT INTO part_check (plant_id,part_id,name,method) VALUES (?,?,?,'camera')",
            (plant, part, "Shape"),
        ).lastrowid
        view = conn.execute(
            "INSERT INTO view (plant_id,part_check_id,name) VALUES (?,?,'Top')", (plant, check),
        ).lastrowid
        recipe = conn.execute(
            """INSERT INTO recipe (plant_id,view_id,version,model,reference_ids_json,threshold,likely_threshold,
               artifact_sha256,station_profile,created_by) VALUES (?,?,1,'dino-knn','[]',0.5,0.75,'fixture','fixture',1)""",
            (plant, view),
        ).lastrowid
        for suffix, kind in (("NORMAL", "looks_normal"), ("FLAG", "look_here"), ("RETAKE", "retake")):
            tag_lot = conn.execute(
                "INSERT INTO lot (plant_id,lot_no,part_id,qty,kind) VALUES (?,?,?,4,'incoming')",
                (plant, f"LOT-TAG-{suffix}", part),
            ).lastrowid
            details = {"kind": kind, "pass_cue": kind == "looks_normal", "hidden": False, "reason": "Sample advice"}
            conn.execute(
                """INSERT INTO bench_advice (plant_id,lot_id,seq,view_id,recipe_id,recipe_version,created_at,
                   tag,details,engine,trust) VALUES (?,?,1,?,?,1,'2026-12-21T00:00:00Z',?,?,'fake','server')""",
                (plant, tag_lot, view, recipe, kind, json.dumps(details)),
            )
