"""Append-only SQLite schema migrations, applied in order under one write lock."""

from .db import SQLiteDatabase

MIGRATIONS = (
    (
        """CREATE TABLE user (
            id INTEGER PRIMARY KEY, plant_id TEXT NOT NULL, name TEXT NOT NULL,
            photo_sha TEXT, role TEXT NOT NULL CHECK (role IN ('inspector','senior','lead','owner','setup')),
            pin_hash TEXT NOT NULL, lead_pin_hash TEXT, failed_tries INTEGER NOT NULL DEFAULT 0,
            locked_until TEXT, active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0,1)),
            UNIQUE (plant_id,id)
        )""",
        """CREATE TABLE part (
            id INTEGER PRIMARY KEY, plant_id TEXT NOT NULL, part_no TEXT NOT NULL,
            name TEXT NOT NULL, customer TEXT, drawing_rev TEXT,
            critical INTEGER NOT NULL DEFAULT 0 CHECK (critical IN (0,1)),
            plan_kind TEXT NOT NULL CHECK (plan_kind IN ('sample','all')),
            sample_n INTEGER, accept_ac INTEGER,
            status TEXT NOT NULL DEFAULT 'manual', status_reason TEXT,
            UNIQUE (plant_id,part_no), UNIQUE (plant_id,id)
        )""",
        """CREATE TABLE part_check (
            id INTEGER PRIMARY KEY, plant_id TEXT NOT NULL, part_id INTEGER NOT NULL,
            name TEXT NOT NULL, defect_type TEXT, method TEXT NOT NULL CHECK (method IN ('camera','eye','gauge')),
            critical INTEGER NOT NULL DEFAULT 0 CHECK (critical IN (0,1)),
            FOREIGN KEY (plant_id,part_id) REFERENCES part (plant_id,id)
        )""",
        """CREATE TABLE lot (
            id INTEGER PRIMARY KEY, plant_id TEXT NOT NULL, lot_no TEXT NOT NULL,
            part_id INTEGER NOT NULL, qty INTEGER NOT NULL CHECK (qty > 0), supplier TEXT,
            kind TEXT NOT NULL CHECK (kind IN ('incoming','production','reinspection')),
            linked_ncr_id INTEGER, status TEXT NOT NULL DEFAULT 'open'
                CHECK (status IN ('open','held','decided','reopened')),
            entered_after INTEGER NOT NULL DEFAULT 0 CHECK (entered_after IN (0,1)),
            UNIQUE (plant_id,lot_no), UNIQUE (plant_id,id),
            FOREIGN KEY (plant_id,part_id) REFERENCES part (plant_id,id)
        )""",
        """CREATE TABLE piece (
            id INTEGER PRIMARY KEY, plant_id TEXT NOT NULL, lot_id INTEGER NOT NULL,
            seq INTEGER NOT NULL CHECK (seq > 0),
            call TEXT NOT NULL CHECK (call IN ('okay','glanced','defect','unsure')),
            defect_type TEXT, seconds REAL CHECK (seconds >= 0),
            blind INTEGER NOT NULL DEFAULT 0 CHECK (blind IN (0,1)),
            seed INTEGER NOT NULL DEFAULT 0 CHECK (seed IN (0,1)),
            entered_after INTEGER NOT NULL DEFAULT 0 CHECK (entered_after IN (0,1)), undone_reason TEXT,
            UNIQUE (plant_id,lot_id,seq),
            FOREIGN KEY (plant_id,lot_id) REFERENCES lot (plant_id,id)
        )""",
        """CREATE TABLE lot_decision (
            id INTEGER PRIMARY KEY, plant_id TEXT NOT NULL, lot_id INTEGER NOT NULL,
            outcome TEXT NOT NULL CHECK (outcome IN ('accept','reject','hold','reopen')),
            reason TEXT, decided_by INTEGER NOT NULL,
            lead_pin_used INTEGER NOT NULL DEFAULT 0 CHECK (lead_pin_used IN (0,1)),
            FOREIGN KEY (plant_id,lot_id) REFERENCES lot (plant_id,id),
            FOREIGN KEY (plant_id,decided_by) REFERENCES user (plant_id,id)
        )""",
        """CREATE TABLE audit (
            id INTEGER PRIMARY KEY, plant_id TEXT NOT NULL, at TEXT NOT NULL,
            user_id INTEGER, action TEXT NOT NULL, entity TEXT NOT NULL,
            entity_id INTEGER, detail_json TEXT NOT NULL,
            FOREIGN KEY (plant_id,user_id) REFERENCES user (plant_id,id)
        )""",
        """CREATE TRIGGER audit_no_update BEFORE UPDATE ON audit
            BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END""",
        """CREATE TRIGGER audit_no_delete BEFORE DELETE ON audit
            BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END""",
        """CREATE TABLE demo_meta (
            plant_id TEXT NOT NULL, key TEXT NOT NULL, value TEXT NOT NULL,
            PRIMARY KEY (plant_id,key)
        )""",
    ),
    (
        """CREATE TABLE defect_type (
            id INTEGER PRIMARY KEY, plant_id TEXT NOT NULL, part_id INTEGER NOT NULL,
            label TEXT NOT NULL, icon_key TEXT NOT NULL, UNIQUE (plant_id,part_id,label),
            FOREIGN KEY (plant_id,part_id) REFERENCES part (plant_id,id)
        )""",
    ),
    (
        "ALTER TABLE lot ADD COLUMN opened_at TEXT",
        "ALTER TABLE lot ADD COLUMN inspector_id INTEGER REFERENCES user(id)",
        "ALTER TABLE lot ADD COLUMN paper_matched INTEGER NOT NULL DEFAULT 0 CHECK (paper_matched IN (0,1))",
        """UPDATE lot SET opened_at=(SELECT at FROM audit WHERE audit.plant_id=lot.plant_id
           AND entity='lot' AND entity_id=lot.id AND action='open' ORDER BY id LIMIT 1),
           inspector_id=(SELECT user_id FROM audit WHERE audit.plant_id=lot.plant_id
           AND entity='lot' AND entity_id=lot.id AND action='open' ORDER BY id LIMIT 1)""",
    ),
    (
        """CREATE TABLE station (
            id INTEGER PRIMARY KEY, plant_id TEXT NOT NULL, name TEXT NOT NULL, camera_serial TEXT,
            profile_version INTEGER NOT NULL DEFAULT 1, config_hash TEXT NOT NULL DEFAULT '',
            UNIQUE (plant_id,id), UNIQUE (plant_id,name)
        )""",
        "CREATE UNIQUE INDEX part_check_plant_id ON part_check (plant_id,id)",
        "CREATE UNIQUE INDEX piece_plant_id ON piece (plant_id,id)",
        """CREATE TABLE view (
            id INTEGER PRIMARY KEY, plant_id TEXT NOT NULL, part_check_id INTEGER NOT NULL,
            name TEXT NOT NULL, template_sha TEXT, mask_sha TEXT, jig_id TEXT,
            UNIQUE (plant_id,id), UNIQUE (plant_id,part_check_id,name),
            FOREIGN KEY (plant_id,part_check_id) REFERENCES part_check (plant_id,id)
        )""",
        """CREATE TABLE recipe (
            id INTEGER PRIMARY KEY, plant_id TEXT NOT NULL, view_id INTEGER NOT NULL, version INTEGER NOT NULL,
            model TEXT NOT NULL CHECK (model IN ('dino-knn','patchcore')),
            reference_ids_json TEXT NOT NULL, threshold REAL NOT NULL,
            likely_threshold REAL NOT NULL CHECK (likely_threshold >= threshold),
            artifact_sha256 TEXT NOT NULL, station_profile TEXT NOT NULL, created_by INTEGER NOT NULL,
            approved_by INTEGER, approved_at TEXT, supersedes INTEGER,
            CHECK ((approved_by IS NULL) = (approved_at IS NULL)),
            UNIQUE (plant_id,id), UNIQUE (plant_id,view_id,version),
            FOREIGN KEY (plant_id,view_id) REFERENCES view (plant_id,id),
            FOREIGN KEY (plant_id,created_by) REFERENCES user (plant_id,id),
            FOREIGN KEY (plant_id,approved_by) REFERENCES user (plant_id,id),
            FOREIGN KEY (plant_id,supersedes) REFERENCES recipe (plant_id,id)
        )""",
        """CREATE TRIGGER recipe_frozen_update BEFORE UPDATE ON recipe WHEN OLD.approved_at IS NOT NULL
            BEGIN SELECT RAISE(ABORT,'approved recipes are immutable'); END""",
        """CREATE TRIGGER recipe_frozen_delete BEFORE DELETE ON recipe WHEN OLD.approved_at IS NOT NULL
            BEGIN SELECT RAISE(ABORT,'approved recipes are immutable'); END""",
        """CREATE TABLE capture (
            id INTEGER PRIMARY KEY, plant_id TEXT NOT NULL, piece_id INTEGER NOT NULL, view_id INTEGER NOT NULL,
            image_sha256 TEXT, captured_at TEXT NOT NULL,
            FOREIGN KEY (plant_id,piece_id) REFERENCES piece (plant_id,id),
            FOREIGN KEY (plant_id,view_id) REFERENCES view (plant_id,id)
        )""",
        """CREATE TABLE piece_tag (
            id INTEGER PRIMARY KEY, plant_id TEXT NOT NULL, piece_id INTEGER NOT NULL, view_id INTEGER NOT NULL,
            tag TEXT NOT NULL CHECK (tag IN ('looks_normal','look_here','retake','manual')),
            hidden INTEGER NOT NULL DEFAULT 0 CHECK (hidden IN (0,1)), recipe_id INTEGER NOT NULL,
            recipe_version INTEGER NOT NULL, engine TEXT NOT NULL,
            trust TEXT NOT NULL CHECK (trust IN ('client','server')), latency_ms REAL, score REAL,
            FOREIGN KEY (plant_id,piece_id) REFERENCES piece (plant_id,id),
            FOREIGN KEY (plant_id,view_id) REFERENCES view (plant_id,id),
            FOREIGN KEY (plant_id,recipe_id) REFERENCES recipe (plant_id,id)
        )""",
    ),
    (
        "ALTER TABLE station ADD COLUMN camera_index INTEGER NOT NULL DEFAULT 0",
        "ALTER TABLE station ADD COLUMN exposure REAL",
        "ALTER TABLE station ADD COLUMN wb REAL",
        "ALTER TABLE station ADD COLUMN focus REAL",
        "ALTER TABLE station ADD COLUMN light_id TEXT",
        "ALTER TABLE station ADD COLUMN jig_ids TEXT NOT NULL DEFAULT '[]'",
        "ALTER TABLE station ADD COLUMN camera_fps REAL",
        "ALTER TABLE recipe ADD COLUMN station_id INTEGER REFERENCES station(id)",
        """CREATE TABLE station_trial (
            id INTEGER PRIMARY KEY, plant_id TEXT NOT NULL, station_id INTEGER NOT NULL, config_hash TEXT NOT NULL,
            passed INTEGER NOT NULL CHECK (passed IN (0,1)), spread REAL NOT NULL, gap REAL NOT NULL,
            limit_value REAL NOT NULL, score_json TEXT NOT NULL, recorded_by INTEGER NOT NULL,
            FOREIGN KEY (plant_id,station_id) REFERENCES station (plant_id,id),
            FOREIGN KEY (plant_id,recorded_by) REFERENCES user (plant_id,id)
        )""",
        """CREATE TABLE recipe_station_status (
            plant_id TEXT NOT NULL, recipe_id INTEGER NOT NULL, reason TEXT NOT NULL,
            PRIMARY KEY (plant_id,recipe_id),
            FOREIGN KEY (plant_id,recipe_id) REFERENCES recipe (plant_id,id)
        )""",
    ),
    (
        """CREATE TABLE bench_advice (
            plant_id TEXT NOT NULL, lot_id INTEGER NOT NULL, seq INTEGER NOT NULL,
            view_id INTEGER NOT NULL, recipe_id INTEGER NOT NULL, recipe_version INTEGER NOT NULL,
            created_at TEXT NOT NULL, tag TEXT NOT NULL, image_sha TEXT, reference_sha TEXT,
            retakes INTEGER NOT NULL DEFAULT 0, details TEXT NOT NULL,
            engine TEXT NOT NULL, trust TEXT NOT NULL, latency_ms REAL, score REAL,
            PRIMARY KEY (plant_id,lot_id,seq),
            FOREIGN KEY (plant_id,lot_id) REFERENCES lot (plant_id,id),
            FOREIGN KEY (plant_id,view_id) REFERENCES view (plant_id,id),
            FOREIGN KEY (plant_id,recipe_id) REFERENCES recipe (plant_id,id)
        )""",
    ),
)


def migrate(db: SQLiteDatabase) -> int:
    with db.transaction() as conn:
        current = conn.execute("PRAGMA user_version").fetchone()[0]
        if current > len(MIGRATIONS):
            raise RuntimeError(f"Database schema {current} is newer than this app")
        for version, statements in enumerate(MIGRATIONS[current:], start=current + 1):
            for statement in statements:
                conn.execute(statement)
            conn.execute(f"PRAGMA user_version = {version}")
    return len(MIGRATIONS)
