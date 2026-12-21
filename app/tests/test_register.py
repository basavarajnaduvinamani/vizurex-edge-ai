from io import BytesIO

import pytest
from openpyxl import load_workbook

from app.tests.test_bench import bench
from app.tests.test_lot_decision import lead_signin


def _paper(client, inspector, lot_no="LOT-PAPER", *, day="2026-12-18", outcome="reject"):
    return client.post("/lots/entered-after/new", data={
        "lot_no": lot_no, "part_id": 1, "inspector_id": inspector, "qty": 40, "sampled": 12,
        "original_time": f"{day}T09:45", "defect_rows": "Nick: 2\nBurr: 1", "outcome": outcome,
        "reason": "Paper record transcribed",
    })


@pytest.fixture
def register(bench):
    client, inspector, lot, db = bench
    lead_signin(client, db)
    return client, inspector, lot, db


def test_register_xlsx_columns(register):
    client, _, _, _ = register
    response = client.get("/register.xlsx")
    workbook = load_workbook(BytesIO(response.content), read_only=True)
    assert next(workbook.active.values) == (
        "Date", "Part", "Qty", "Sampled", "Okay", "Glanced: no issue", "Flags", "Confirmed defects",
        "Decision", "Inspector", "Minutes", "NCR", "Recipe@version", "Entered after",
    )


def test_register_filters(register):
    client, inspector, _, _ = register
    assert _paper(client, inspector).status_code == 200
    assert _paper(client, inspector, "LOT-PAPER-NEXT", day="2026-12-19", outcome="accept").status_code == 200
    response = client.get("/register", params={
        "from": "2026-12-18", "to": "2026-12-18", "decision": "reject",
        "part": "BRK-1001", "inspector": inspector,
    })
    assert 'LOT-PAPER</a>' in response.text
    assert 'LOT-PAPER-NEXT</a>' not in response.text
    assert '/register.xlsx?from=2026-12-18&amp;to=2026-12-18&amp;decision=reject' in response.text


def test_entered_after_marked(register):
    client, inspector, _, db = register
    assert "Entered after" in _paper(client, inspector).text
    assert "Entered after" in client.get("/register").text
    workbook = load_workbook(BytesIO(client.get("/register.xlsx?q=LOT-PAPER").content), read_only=True)
    entry = list(workbook.active.values)[1]
    assert entry[3:8] == (12, 9, 0, None, 3)
    assert entry[-1] == "Yes"
    with db.connection() as conn:
        assert conn.execute("SELECT count(*) FROM piece WHERE entered_after=1").fetchone()[0] == 12
        assert conn.execute("SELECT count(*) FROM audit WHERE action='entered_after'").fetchone()[0] == 1


def test_inspector_cannot_view_register(bench):
    client, _, _, _ = bench
    for path in ("/register", "/register.xlsx", "/register.csv", "/lot/1", "/lots/entered-after/new"):
        assert client.get(path).status_code == 403, path


def test_cutover_counter(register):
    client, _, lot, db = register
    assert "Cutover check: 0 of 20 lots matched paper" in client.get("/today").text
    for _ in range(2):
        response = client.post(f"/lot/{lot}/paper-match")
        assert "Cutover check: 1 of 20 lots matched paper" in response.text
    with db.connection() as conn:
        assert conn.execute("SELECT count(*) FROM audit WHERE action='paper_match'").fetchone()[0] == 1
