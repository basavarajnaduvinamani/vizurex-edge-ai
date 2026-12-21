import json
import re
import sqlite3
from dataclasses import asdict
from pathlib import Path

import pytest

from app.tests.test_bench import bench
from visurex_app.auth.pins import hash_pin
from visurex_app.db import SQLiteDatabase
from visurex_app.domain.recipes import approve, create_recipe
from visurex_app.migrations import migrate
from visurex_app.repository import Repository
from visurex_app.scoring.engine import Recipe, ScoreRequest, engine_for
from visurex_app.scoring.fake import FIXTURES
from visurex_app.scoring.tags import Part, tag_for
from visurex_app.settings import Settings

CASES = json.loads(FIXTURES.read_text(encoding="utf-8"))
EXAMPLE = Recipe(1, 1, 0.5, 0.7, "fixture")


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_tag_rule_fixtures(case):
    result = engine_for(Settings(mode="demo", engine="fake")).score(
        ScoreRequest(1, 1, 1, case["id"].encode("ascii"), None)
    )
    assert asdict(tag_for(result, EXAMPLE, Part(case["critical"]), blind=case["blind"],
                           shadow=case["shadow"])) == case["expected"]


def test_engine_protocol_fakes():
    fake = engine_for(Settings(mode="plant", engine="fake"))
    assert fake.status(EXAMPLE).state == "ready"
    assert fake.score(ScoreRequest(1, 1, 1, b"at_threshold", None)).score == 0.5
    for mode, name in (("demo", "browser-onnx"), ("plant", "gpu-worker")):
        engine = engine_for(Settings(mode=mode))
        assert engine.name == name
        if mode == "plant":
            assert engine.status(EXAMPLE).state == "warming"
    with pytest.raises(ValueError, match="Supply one"):
        ScoreRequest(1, 1, 1, None, None)


@pytest.fixture
def registered_view(tmp_path):
    db = SQLiteDatabase(tmp_path / "recipe.sqlite")
    migrate(db)
    repo = Repository(db, "p")
    author = repo.add_user(name="Example author", role="lead", pin_hash=hash_pin("2413"), actor_id=None)
    reviewer = repo.add_user(name="Example reviewer", role="lead", pin_hash=hash_pin("3412"), actor_id=None)
    with db.transaction() as conn:
        conn.execute("INSERT INTO part (plant_id,name,part_no,plan_kind) VALUES ('p','Example','P1','all')")
        conn.execute("INSERT INTO part_check (plant_id,part_id,name,method) VALUES ('p',1,'Weld','eye')")
        conn.execute("INSERT INTO view (plant_id,part_check_id,name) VALUES ('p',1,'Top')")
        conn.execute("INSERT INTO station (plant_id,name,config_hash) VALUES ('p','Fixture','fixture')")
        conn.execute(
            """INSERT INTO station_trial (plant_id,station_id,config_hash,passed,spread,gap,limit_value,
               score_json,recorded_by) VALUES ('p',1,'fixture',1,0,1,0.33,'[]',?)""", (author,),
        )
    return db, author, reviewer


def _new(db, author, *, threshold=0.5):
    return create_recipe(db, "p", 1, author, model="dino-knn", reference_ids=[3, 4],
                         threshold=threshold, likely_threshold=0.7, artifact_sha256="0" * 64,
                         station_profile="fixture", station_id=1)


def test_recipe_immutable(registered_view):
    db, author, reviewer = registered_view
    ident = _new(db, author)
    with pytest.raises(PermissionError):
        approve(db, "p", ident, author)
    approve(db, "p", ident, reviewer)
    with pytest.raises(sqlite3.IntegrityError, match="immutable"):
        with db.transaction() as conn:
            conn.execute("UPDATE recipe SET threshold=0.6 WHERE id=?", (ident,))


def test_recipe_supersedes_chain(registered_view):
    db, author, reviewer = registered_view
    first = _new(db, author)
    approve(db, "p", first, reviewer)
    second = _new(db, author, threshold=0.6)
    with db.connection() as conn:
        assert tuple(conn.execute("SELECT supersedes,version,threshold FROM recipe WHERE id=?",
                                  (second,)).fetchone()) == (first, 2, 0.6)
        assert conn.execute("SELECT threshold FROM recipe WHERE id=?", (first,)).fetchone()[0] == 0.5


def test_no_auto_state():
    package = Path(__file__).resolve().parents[1] / "visurex_app"
    for path in [*(package / "scoring").glob("*.py"), package / "static" / "tags.mjs"]:
        assert not re.search(r"['\"]auto['\"]", path.read_text(encoding="utf-8")), path


def test_score_never_in_inspector_html(bench):
    client, _, lot, _ = bench
    html = client.get(f"/bench/lot/{lot}").text.casefold()
    assert all(name not in html for name in ("threshold", "latency_ms", "patch_map", "raw_score"))
