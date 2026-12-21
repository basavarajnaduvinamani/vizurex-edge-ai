"""Stable, fictional demo records for the normalized sample workspace."""

import hashlib
from datetime import date, datetime, time, timedelta, timezone

from ..db import SQLiteDatabase
from ..migrations import migrate
from ..settings import Settings

DEMO_PEOPLE = (
    ("Asha", "inspector", "1111", None),
    ("Ravi", "inspector", "2222", None),
    ("Meera", "senior", "3333", None),
    ("Lead", "lead", "4444", "444444"),
    ("Owner", "owner", "5555", None),
)
DEMO_PARTS = (
    ("W-12", "Flat washer", "assisting", 0),
    ("B-40", "Mounting bracket", "shadowing", 0),
    ("S-08", "Bushing", "collecting", 0),
    ("M8", "Hex nut", "manual", 0),
    ("P-3", "Caliper pin", "manual", 1),
    ("C-2", "Spring clip", "manual", 0),
    ("FL-1", "Flange", "manual", 0),
    ("AX-2", "Axle spacer", "manual", 0),
    ("CP-3", "Cap plate", "manual", 0),
    ("SR-4", "Seal retainer", "manual", 0),
    ("WH-5", "Wheel shim", "manual", 0),
    ("FK-6", "Flat key", "manual", 0),
)
PAPER_SAMPLE = "part_no,name\nSP-101,Spacer\nPL-102,Lock plate\nWT-104,Wave washer"


def seed_demo(db: SQLiteDatabase, settings: Settings, day: date) -> None:
    if settings.mode != "demo":
        raise ValueError("Only demo databases can be seeded.")
    migrate(db)
    plant = settings.plant_id
    with db.transaction() as conn:
        conn.executemany(
            "INSERT INTO user (id,plant_id,name,role,pin_hash,lead_pin_hash) VALUES (?,?,?,?,?,?)",
            [(index, plant, name, role, f"demo-pin:{pin}", f"demo-pin:{lead}" if lead else None)
             for index, (name, role, pin, lead) in enumerate(DEMO_PEOPLE, 1)],
        )
        conn.executemany(
            """INSERT INTO part (id,plant_id,part_no,name,status,critical,plan_kind,sample_n,accept_ac)
               VALUES (?,?,?,?,?,?,'sample',32,1)""",
            [(index, plant, *part) for index, part in enumerate(DEMO_PARTS, 1)],
        )
        for number in range(1, 18):
            status = "decided" if number <= 14 else "held" if number <= 16 else "open"
            lot_no = "LOT-DEMO-01" if number == 17 else f"LOT-DEMO-{number+1:02}"
            opened = datetime.combine(day - timedelta(days=max(0, 14 - number)), time(3, 0), timezone.utc)
            conn.execute(
                """INSERT INTO lot (id,plant_id,lot_no,part_id,qty,kind,status,entered_after,opened_at,inspector_id)
                   VALUES (?,?,?,?,120,'incoming',?,?,?,1)""",
                (number, plant, lot_no, 1 + (number - 1) % len(DEMO_PARTS),
                 status, int(number == 10), opened.isoformat()),
            )
            if status == "decided":
                conn.execute(
                    """INSERT INTO lot_decision (plant_id,lot_id,outcome,reason,decided_by)
                       VALUES (?,?,'accept','Illustrative sample decision',1)""", (plant, number),
                )
        conn.execute("INSERT INTO demo_meta (plant_id,key,value) VALUES (?,'seeded_on',?)",
                     (plant, day.isoformat()))


def seed_fingerprint(db: SQLiteDatabase) -> str:
    with db.connection() as conn:
        return hashlib.sha256("\n".join(conn.iterdump()).encode()).hexdigest()
