from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from visurex_app.auth.pins import hash_pin
from visurex_app.main import create_app
from visurex_app.repository import Repository
from visurex_app.settings import Settings

FIXTURE = Path(__file__).parent / "fixtures/parts_180.csv"


@pytest.fixture
def parts_plant(tmp_path):
    app = create_app(Settings(mode="plant", data_dir=tmp_path))
    with TestClient(app, base_url="http://localhost") as client:
        db = app.state.database
        repo = Repository(db, "plant-1")
        lead = repo.add_user(name="Example lead", role="lead", pin_hash=hash_pin("2451"), actor_id=None)
        client.post("/signin", data={"user_id": lead, "pin": "2451"})
        yield client, db


def test_csv_import_180_parts(parts_plant):
    client, db = parts_plant
    preview = client.post("/parts/import", files={"file": ("parts.csv", FIXTURE.read_bytes())})
    assert "Preview of 10 of 180 parts." in preview.text
    with db.connection() as conn:
        assert conn.execute("SELECT COUNT(*) FROM part").fetchone()[0] == 0
    assert "180 parts" in client.post("/parts/import/confirm", data={"source": FIXTURE.read_text()}).text
    with db.connection() as conn:
        assert [tuple(row) for row in conn.execute(
            "SELECT status,COUNT(*) FROM part GROUP BY status"
        )] == [("manual", 180)]
        assert conn.execute("SELECT COUNT(*) FROM audit WHERE action='import'").fetchone()[0] == 1


def test_csv_rejects_bad_rows(parts_plant):
    client, db = parts_plant
    source = FIXTURE.read_text().replace("BRK-1002,Example component 2,,A,no,sample,32,1",
                                        "BRK-1002,Example component 2,,A,no,sample,invalid,1")
    response = client.post("/parts/import/confirm", data={"source": source})
    assert response.status_code == 400
    assert "Row 3" in response.text
    with db.connection() as conn:
        assert conn.execute("SELECT COUNT(*) FROM part").fetchone()[0] == 0


def test_csv_reimport_upserts(parts_plant):
    client, db = parts_plant
    source = "\n".join(FIXTURE.read_text().splitlines()[:2])
    assert client.post("/parts/import/confirm", data={"source": source}).status_code == 200
    response = client.post("/parts/import/confirm", data={"source": source.replace("Example component 1", "Updated")})
    assert response.status_code == 200
    with db.connection() as conn:
        assert [tuple(row) for row in conn.execute("SELECT name,status FROM part")] == [("Updated", "manual")]


def test_inspector_cannot_import(parts_plant):
    client, db = parts_plant
    inspector = Repository(db, "plant-1").add_user(name="Example inspector", role="inspector",
                                                   pin_hash=hash_pin("5124"), actor_id=None)
    client.post("/signin", data={"user_id": inspector, "pin": "5124"})
    assert client.get("/parts/import").status_code == 403
    assert client.post("/parts/import/confirm", data={"source": FIXTURE.read_text()}).status_code == 403


def test_today_checklist_ticks(parts_plant):
    client, db = parts_plant
    assert "Import parts</a> <span>To do" in client.get("/today").text
    client.post("/parts/import/confirm", data={"source": FIXTURE.read_text()})
    Repository(db, "plant-1").add_user(name="Example inspector", role="inspector",
                                     pin_hash=hash_pin("5124"), actor_id=None)
    response = client.get("/today")
    assert "Import parts</a> <span>Done" in response.text
    assert "Add users</a> <span>Done" in response.text
    assert "Station check <span>Comes later" in response.text
