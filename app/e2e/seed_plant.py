"""Seed only the isolated Playwright database before launching the plant server."""

import sys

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
