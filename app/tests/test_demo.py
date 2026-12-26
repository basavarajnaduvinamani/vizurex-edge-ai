# The original demo sign-in remains at /welcome.
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from sqlite3 import connect
from contextlib import closing

import pytest
from fastapi.testclient import TestClient
from PIL import Image

import app.main as sample_app
from visurex_app.db import SQLiteDatabase
from visurex_app.demo.images import SAMPLE_NAMES, drawing
from visurex_app.demo.reset import reset_if_due
from visurex_app.demo.seed import PAPER_SAMPLE, seed_demo, seed_fingerprint
from visurex_app.settings import Settings

DAY = date(2026, 12, 21)


def test_demo_seed_deterministic(tmp_path):
    settings = Settings(mode="demo", data_dir=tmp_path)
    first, second = [SQLiteDatabase(tmp_path / name) for name in ("a.sqlite", "b.sqlite")]
    seed_demo(first, settings, DAY)
    seed_demo(second, settings, DAY)
    assert seed_fingerprint(first) == seed_fingerprint(second)
    with first.connection() as conn:
        assert conn.execute("SELECT count(*) FROM part").fetchone()[0] == 12
        assert conn.execute("SELECT count(*) FROM lot WHERE status='decided'").fetchone()[0] == 14
        assert conn.execute("SELECT count(*) FROM lot WHERE status='held'").fetchone()[0] == 2


def test_demo_reset_on_new_day(tmp_path, monkeypatch):
    settings = Settings(mode="demo", data_dir=tmp_path)
    db = tmp_path / "demo" / "visurex.sqlite"
    assert reset_if_due(settings, db, DAY)
    assert not reset_if_due(settings, db, DAY)
    with closing(connect(db)) as conn, conn:
        conn.execute("UPDATE lot SET status='held' WHERE lot_no='LOT-DEMO-01'")

    monkeypatch.setenv("VISUREX_DB", str(tmp_path / "sessions.sqlite"))
    monkeypatch.setattr(sample_app, "demo_day", lambda: DAY)
    with TestClient(sample_app.app) as client:
        client.post("/signin/owner")
        response = client.post("/action/import/parts", data={"csv": PAPER_SAMPLE})
        assert "SP-101" in response.text
        tomorrow = DAY.replace(day=22)
        assert reset_if_due(settings, db, tomorrow)
        monkeypatch.setattr(sample_app, "demo_day", lambda: tomorrow)
        assert client.get("/parts").status_code == 403
        client.post("/signin/owner")
        assert "SP-101" not in client.get("/parts").text
    with closing(connect(db)) as conn:
        assert conn.execute("SELECT status FROM lot WHERE lot_no='LOT-DEMO-01'").fetchone()[0] == "open"


def test_demo_rejects_uploads(tmp_path, monkeypatch):
    monkeypatch.setenv("VISUREX_DB", str(tmp_path / "sessions.sqlite"))
    with TestClient(sample_app.app) as client:
        client.post("/signin/owner")
        result = client.post("/action/import/parts", files={"file": ("private.jpg", b"payload")})
        assert result.status_code == 403
        assert result.text == "The demo keeps only its sample pictures."
        wrong = client.post("/action/import/parts", data={"csv": "part_no,name\nT-1,Custom"})
        assert wrong.status_code == 409


def test_plant_mode_never_seeds(tmp_path):
    settings = Settings(mode="plant", data_dir=tmp_path)
    db = tmp_path / "plant.sqlite"
    with pytest.raises(ValueError, match="Only demo"):
        seed_demo(SQLiteDatabase(db), settings, DAY)
    with pytest.raises(ValueError, match="Only demo"):
        reset_if_due(settings, db, DAY)
    assert not db.exists()


def test_demo_images_generated(tmp_path):
    settings = Settings(mode="demo", data_dir=tmp_path)
    reset_if_due(settings, tmp_path / "demo.sqlite", DAY)
    assert sorted(path.stem for path in (tmp_path / "images").glob("*.png")) == sorted(SAMPLE_NAMES)
    for path in (tmp_path / "images").glob("*.png"):
        with Image.open(path) as image:
            assert image.size == (224, 224)
            assert image.tobytes() == drawing(path.stem).tobytes()
    normal, scratch = [drawing(name).tobytes() for name in ("washer-normal", "washer-scratch")]
    assert normal != scratch


def test_reset_is_atomic(tmp_path):
    settings = Settings(mode="demo", data_dir=tmp_path)
    path = tmp_path / "demo.sqlite"
    reset_if_due(settings, path, DAY)
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(reset_if_due, settings, path, DAY.replace(day=22)) for _ in range(4)]
        assert [job.result() for job in jobs].count(True) == 1
    with closing(connect(path)) as conn:
        assert conn.execute("SELECT count(*) FROM part").fetchone()[0] == 12


def test_demo_limits_write_requests(tmp_path, monkeypatch):
    monkeypatch.setenv("VISUREX_DB", str(tmp_path / "sessions.sqlite"))
    with TestClient(sample_app.app) as client:
        assert client.get("/welcome").status_code == 200
        initial = [client.post("/signin/owner", follow_redirects=False).status_code for _ in range(30)]
        assert set(initial) == {303}
        assert client.post("/signin/owner").status_code == 429


def test_demo_paper_entry_uses_the_sample_record(tmp_path, monkeypatch):
    monkeypatch.setenv("VISUREX_DB", str(tmp_path / "paper.sqlite"))
    with TestClient(sample_app.app) as client:
        client.post("/signin/lead")
        response = client.post("/action/paper-sample/demo")
        assert "L-117" in response.text
        assert "Entered after" in response.text
