import pytest
from fastapi.testclient import TestClient

from visurex_app.auth.pins import hash_pin
from visurex_app.domain.plan import sample_size
from visurex_app.main import create_app
from visurex_app.repository import Repository
from visurex_app.settings import Settings


@pytest.fixture
def bench(tmp_path):
    app = create_app(Settings(mode="plant", data_dir=tmp_path))
    with TestClient(app, base_url="http://localhost") as client:
        repo = Repository(app.state.database, "plant-1")
        user = repo.add_user(name="Example inspector", role="inspector", pin_hash=hash_pin("5231"), actor_id=None)
        with repo.db.transaction() as conn:
            part = conn.execute(
                "INSERT INTO part (plant_id,part_no,name,plan_kind,sample_n,accept_ac) VALUES (?,?,?,?,?,?)",
                ("plant-1", "BRK-1001", "Example component", "sample", 32, 1),
            ).lastrowid
        client.post("/signin", data={"user_id": user, "pin": "5231"})
        response = client.post("/bench", data={"lot_no": "LOT-0001", "part_id": part, "qty": 100, "kind": "incoming"})
        assert response.status_code == 200
        lot = int(response.url.path.split("/")[-1])
        yield client, user, lot, repo.db


@pytest.mark.parametrize(("plan", "n", "qty", "expected"), [
    ("sample", 32, 100, 32), ("sample", 32, 10, 10), ("all", None, 100, 100),
])
def test_sample_size_from_plan(plan, n, qty, expected):
    assert sample_size({"plan_kind": plan, "sample_n": n}, qty) == expected


def _piece(client, lot, seq, call="okay"):
    return client.post(f"/api/lot/{lot}/piece", json={"seq": seq, "call": call, "seconds": 0.8})


def test_piece_commit_resume(bench):
    client, user, lot, _ = bench
    for seq in range(1, 6):
        assert _piece(client, lot, seq).status_code == 200
    client.cookies.clear()
    client.post("/signin", data={"user_id": user, "pin": "5231"})
    response = client.get("/bench", params={"lot_no": "LOT-0001"})
    assert 'data-seq="6"' in response.text
    assert "5 of 32" in response.text


def test_undo_requires_reason(bench):
    client, _, lot, db = bench
    _piece(client, lot, 1)
    assert client.post(f"/api/lot/{lot}/undo", json={"reason": " "}).status_code == 400
    response = client.post(f"/api/lot/{lot}/undo", json={"reason": "Wrong piece"})
    assert response.json()["checked"] == 0
    assert response.json()["next_seq"] == 2
    assert _piece(client, lot, 2).json()["checked"] == 1
    with db.connection() as conn:
        assert conn.execute("SELECT undone_reason FROM piece WHERE seq=1").fetchone()[0] == "Wrong piece"


def test_unsure_goes_to_waiting_tray(bench):
    client, _, lot, _ = bench
    result = _piece(client, lot, 1, "unsure").json()
    assert result["waiting"] == result["checked"] == 1
    assert result["defects"] == 0


def test_piece_seq_unique(bench):
    client, _, lot, db = bench
    assert _piece(client, lot, 1).json() == _piece(client, lot, 1).json()
    assert _piece(client, lot, 1, "unsure").status_code == 409
    with db.connection() as conn:
        assert conn.execute("SELECT COUNT(*) FROM piece").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM audit WHERE entity='piece'").fetchone()[0] == 1
