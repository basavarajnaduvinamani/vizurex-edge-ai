import base64
import json
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import FastAPI, Form, Request
from fastapi.testclient import TestClient
from itsdangerous import TimestampSigner

from visurex_app.auth.permissions import permits
from visurex_app.auth.pins import LOCKOUT, SignInError, hash_pin, sign_in
from visurex_app.auth.session import require_lead_pin
from visurex_app.main import create_app
from visurex_app.repository import Repository
from visurex_app.settings import Settings

KEY = "test-only-signing-key"


@pytest.fixture
def plant(tmp_path):
    app: FastAPI = create_app(Settings(mode="plant", data_dir=tmp_path, secret_key=KEY))

    @app.post("/test-reject")
    def reject(request: Request, pin: str = Form()):
        return {"user": require_lead_pin(request, pin)["id"]}

    with TestClient(app, base_url="http://localhost") as client:
        db = app.state.database
        repository = Repository(db, "plant-1")
        inspector = repository.add_user(name="Inspector", role="inspector",
                                        pin_hash=hash_pin("1245"), actor_id=None)
        lead = repository.add_user(name="Lead", role="lead", pin_hash=hash_pin("2514"),
                                   lead_pin_hash=hash_pin("351465", digits=6), actor_id=None)
        yield client, db, inspector, lead


def test_pin_lockout(plant):
    _, db, user, _ = plant
    now = datetime.now(timezone.utc)
    for _ in range(2):
        with pytest.raises(SignInError, match="PIN did not match"):
            sign_in(db, "plant-1", user, "0000", now=now)
    with pytest.raises(SignInError, match=LOCKOUT):
        sign_in(db, "plant-1", user, "0000", now=now)
    with pytest.raises(SignInError, match=LOCKOUT):
        sign_in(db, "plant-1", user, "1245", now=now + timedelta(seconds=59))
    assert sign_in(db, "plant-1", user, "1245", now=now + timedelta(seconds=60)) == "inspector"


def test_lead_pin_required_for_reject(plant):
    client, _, inspector, lead = plant
    client.post("/signin", data={"user_id": inspector, "pin": "1245"})
    assert client.post("/test-reject", data={"pin": "000000"}).status_code == 403
    assert client.get("/station/users").status_code == 403
    client.post("/signin", data={"user_id": lead, "pin": "2514"})
    assert client.post("/test-reject", data={"pin": "000000"}).status_code == 403
    assert client.post("/test-reject", data={"pin": "351465"}).json() == {"user": lead}


@pytest.mark.parametrize(("role", "action", "author"), [
    ("inspector", "approve_recipe", False), ("inspector", "decide_held_lot", False),
    ("senior", "approve_recipe", False), ("lead", "edit_decided_lot", False),
    ("lead", "approve_recipe", True), ("owner", "inspect", False),
    ("setup", "blind_label", False), ("setup", "approve_recipe", False),
])
def test_role_matrix(role, action, author):
    assert not permits(role, action, is_author=author)


def test_pin_not_logged(plant, caplog):
    client, db, inspector, _ = plant
    assert client.post("/signin", data={"user_id": inspector, "pin": "6740"}).status_code == 403
    assert client.post("/signin", data={"user_id": inspector, "pin": "1245"}).status_code == 200
    with db.connection() as conn:
        audit_rows = repr([tuple(row) for row in conn.execute("SELECT * FROM audit")])
    for pin in ("6740", "1245"):
        assert pin not in caplog.text
        assert pin not in audit_rows


def test_switch_keeps_lot(plant):
    client, _, inspector, lead = plant
    state = base64.b64encode(json.dumps({"user_id": inspector, "role": "inspector", "lot_id": "L-8"}).encode())
    client.cookies.set("visurex_plant", TimestampSigner(KEY).sign(state).decode())
    assert client.post("/switch").request.url.path == "/signin"
    assert "Open lot L-8" in client.post("/signin", data={"user_id": lead, "pin": "2514"}).text
