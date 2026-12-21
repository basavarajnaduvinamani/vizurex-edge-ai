from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.tests.test_scoring import _new, registered_view
from visurex_app.auth.pins import hash_pin
from visurex_app.capture.camera import FakeCamera, safe_capture
from visurex_app.capture.store import store_image
from visurex_app.domain.recipes import approve
from visurex_app.domain.replacement import replacement_result
from visurex_app.domain.station import config_hash, verify_station
from visurex_app.main import create_app
from visurex_app.repository import Repository
from visurex_app.settings import Settings


@pytest.mark.parametrize(("good", "defective", "passed"), [
    ([0.1] * 10, [0.7] * 10, True),
    ([0.0, 0.75] * 5, [1.0] * 10, False),
    ([0.0, 0.25] * 5, [0.875] * 10, True),
    ([0.7] * 10, [0.1] * 10, False),
])
def test_replacement_rule(good, defective, passed):
    result = replacement_result(good, defective)
    assert result.passed is passed


def test_config_hash_suspends(registered_view):
    db, author, reviewer = registered_view
    recipe_id = _new(db, author)
    approve(db, "p", recipe_id, reviewer)
    observed = config_hash(camera_serial="camera", exposure=-7, wb=4500, focus=8,
                           light_id="light", jig_ids=["jig"], profile_version=1)
    with db.transaction() as conn:
        assert not verify_station(conn, "p", 1, observed, reviewer)
        assert conn.execute("SELECT reason FROM recipe_station_status WHERE recipe_id=?",
                            (recipe_id,)).fetchone()[0] == "Camera settings changed"


def test_approve_requires_passed_station(registered_view):
    db, author, reviewer = registered_view
    recipe_id = _new(db, author)
    with db.transaction() as conn:
        conn.execute("UPDATE station_trial SET passed=0 WHERE station_id=1")
    with pytest.raises(ValueError, match="needs a passed"):
        approve(db, "p", recipe_id, reviewer)


def test_camera_unplugged_falls_back_manual(tmp_path):
    fake = FakeCamera(tmp_path, unplugged=True)
    assert safe_capture(fake) == (None, "Camera unplugged. Lots continue by hand.")
    app = create_app(Settings(mode="plant", data_dir=tmp_path))
    app.state.camera_factory = lambda *_: fake
    with TestClient(app, base_url="http://localhost") as client:
        repository = Repository(app.state.database, "plant-1")
        user = repository.add_user(name="Fixture setup", role="setup", pin_hash=hash_pin("1537"), actor_id=None)
        client.post("/signin", data={"user_id": user, "pin": "1537"})
        saved = client.post("/station", data={
            "name": "Bench fixture", "serial": "camera", "index": 0, "exposure": -6, "wb": 4500,
            "focus": 10, "light": "light", "jigs": "one",
        })
        assert saved.status_code == 200
        result = client.get("/station/1/preview")
        assert result.status_code == 503
        assert result.json()["detail"] == "Camera unplugged. Lots continue by hand."


def test_image_store_write_once(tmp_path):
    stream = BytesIO()
    Image.new("RGB", (32, 32), "gray").save(stream, format="PNG")
    first = store_image(tmp_path, stream.getvalue())
    original = first[1].stat().st_mtime_ns
    assert store_image(tmp_path, stream.getvalue()) == first
    assert first[1].stat().st_mtime_ns == original
    assert first[1].suffix == ".jpg"
