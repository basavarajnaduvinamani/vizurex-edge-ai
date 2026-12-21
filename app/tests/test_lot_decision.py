import pytest

from app.tests.test_bench import _piece, bench
from visurex_app.auth.pins import hash_pin
from visurex_app.domain.lot_rule import lot_outcome
from visurex_app.repository import Repository


def lead_signin(client, db):
    lead = Repository(db, "plant-1").add_user(name="Example lead", role="lead", pin_hash=hash_pin("1432"),
                                               lead_pin_hash=hash_pin("421356", digits=6), actor_id=None)
    client.post("/signin", data={"user_id": lead, "pin": "1432"})


def fill_lot(client, lot, defects=0):
    for seq in range(1, 33):
        response = client.post(f"/api/lot/{lot}/piece", json={
            "seq": seq, "seconds": 1, "call": "defect" if seq <= defects else "okay",
            "defect_type": "Other" if seq <= defects else "",
        })
        assert response.status_code == 200


@pytest.mark.parametrize(("defects", "allowed", "outcome"), [
    (0, 1, "within_plan"), (1, 1, "within_plan"), (2, 1, "sort_required"), (1, 0, "sort_required"),
])
def test_lot_rule(defects, allowed, outcome):
    assert lot_outcome(defects, allowed)[0] == outcome


def test_decision_blocked_by_pending(bench):
    client, _, lot, db = bench
    _piece(client, lot, 1, "unsure")
    response = client.post(f"/lot/{lot}/decision", data={"action": "accept"})
    assert response.status_code == 409
    assert response.json()["detail"] == "1 piece waiting for the lead. Go back."
    lead_signin(client, db)
    assert client.post(f"/lot/{lot}/tray/1", data={"call": "defect"}).status_code == 200
    assert "No pieces waiting" in client.get(f"/lot/{lot}/tray").text


def test_reject_needs_lead_pin(bench):
    client, _, lot, db = bench
    fill_lot(client, lot, defects=2)
    client.post(f"/lot/{lot}/decision", data={"action": "request-hold"})
    lead_signin(client, db)
    response = client.post(f"/lot/{lot}/lead", data={"action": "reject", "pin": "000000", "reason": "Outside plan"})
    assert response.status_code == 403
    response = client.post(f"/lot/{lot}/lead", data={"action": "reject", "pin": "421356", "reason": "Outside plan"})
    assert "Lot rejected by Example lead" in response.text


def test_inspector_cannot_reject(bench):
    client, _, lot, _ = bench
    assert client.post(f"/lot/{lot}/lead", data={"action": "reject", "reason": "Outside plan", "pin": "421356"}).status_code == 403


def test_reopen_creates_record_not_edit(bench):
    client, _, lot, db = bench
    fill_lot(client, lot)
    assert client.post(f"/lot/{lot}/decision", data={"action": "accept"}).status_code == 200
    lead_signin(client, db)
    response = client.post(f"/lot/{lot}/lead", data={"action": "reopen", "pin": "421356", "reason": "Verify a record"})
    assert response.status_code == 200
    with db.connection() as conn:
        assert [tuple(row) for row in conn.execute(
            "SELECT outcome,lead_pin_used FROM lot_decision ORDER BY id"
        )] == [("accept", 0), ("reopen", 1)]


def test_decided_lot_read_only(bench):
    client, _, lot, _ = bench
    fill_lot(client, lot)
    client.post(f"/lot/{lot}/decision", data={"action": "accept"})
    assert _piece(client, lot, 33).status_code == 409
    assert client.post(f"/api/lot/{lot}/undo", json={"reason": "already accepted"}).status_code == 409
