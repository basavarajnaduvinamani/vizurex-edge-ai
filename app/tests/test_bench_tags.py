import json

import pytest

from app.tests.test_bench import bench
from visurex_app.domain.changeover import check_jig
from visurex_app.scoring.engine import Quality, RawScore, Recipe
from visurex_app.scoring.tags import Part, tag_for


def add_advice(db, lot, kind, *, pass_cue=False):
    with db.transaction() as conn:
        plant = "plant-1"
        conn.execute("INSERT OR IGNORE INTO part_check (id,plant_id,part_id,name,method) VALUES (1,?,1,'Edge','camera')", (plant,))
        conn.execute("INSERT OR IGNORE INTO view (id,plant_id,part_check_id,name) VALUES (1,?,1,'Top')", (plant,))
        conn.execute(
            """INSERT OR IGNORE INTO recipe (id,plant_id,view_id,version,model,reference_ids_json,threshold,
               likely_threshold,artifact_sha256,station_profile,created_by) VALUES (1,?,1,1,'dino-knn','[]',0.5,0.75,'sample','sample',1)""", (plant,),
        )
        conn.execute(
            """INSERT INTO bench_advice (plant_id,lot_id,seq,view_id,recipe_id,recipe_version,created_at,
               tag,details,engine,trust) VALUES (?,?,1,1,1,1,'2026-12-21T00:00:00Z',?,?,'fake','server')""",
            (plant, lot, kind, json.dumps({"kind": kind, "hidden": False, "pass_cue": pass_cue})),
        )


def test_pedal_does_not_advance_on_look_here(bench):
    client, _, lot, db = bench
    add_advice(db, lot, "look_here")
    result = client.post(f"/api/lot/{lot}/piece", json={"seq": 1, "call": "glanced", "seconds": 2})
    assert result.status_code == 409
    assert result.json()["detail"] == "Check the circled spot first."


def test_glanced_separate_from_okay(bench):
    client, _, lot, db = bench
    add_advice(db, lot, "looks_normal", pass_cue=True)
    assert client.post(f"/api/lot/{lot}/piece", json={"seq": 1, "call": "glanced", "seconds": 2}).status_code == 200
    assert client.post(f"/api/lot/{lot}/piece", json={"seq": 2, "call": "okay", "seconds": 2}).status_code == 200
    with db.connection() as conn:
        assert [row["call"] for row in conn.execute("SELECT call FROM piece ORDER BY seq")] == ["glanced", "okay"]


def test_okay_on_flag_counts_override(bench):
    client, _, lot, db = bench
    add_advice(db, lot, "look_here")
    entry = {"seq": 1, "call": "okay", "seconds": 2}
    assert client.post(f"/api/lot/{lot}/piece", json=entry).status_code == 409
    assert client.post(f"/api/lot/{lot}/piece", json=entry | {"flag_override": True}).status_code == 200
    with db.connection() as conn:
        detail = conn.execute("SELECT detail_json FROM audit WHERE entity='piece'").fetchone()[0]
        assert json.loads(detail)["flag_override"] is True


def test_changeover_blocks_wrong_jig():
    with pytest.raises(ValueError, match="Wrong jig"):
        check_jig("JG-4", "JG-5")
    check_jig("JG-4", "JG-4")


def test_unconfirmed_flag_blocks_decision(bench):
    client, _, lot, db = bench
    add_advice(db, lot, "look_here")
    result = client.post(f"/lot/{lot}/decision", data={"action": "accept"})
    assert result.status_code == 409
    assert result.json()["detail"] == "Confirm each flagged piece before deciding."


def test_critical_part_no_pass_cue():
    result = tag_for(RawScore(0.1, None, Quality(True), "sample", "fake", 0, "server"),
                     Recipe(1, 1, 0.5, 0.75, "sample"), Part(critical=True))
    assert result.kind == "looks_normal" and not result.pass_cue and result.banner == "check_fully"
