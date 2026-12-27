# The original demo sign-in remains at /welcome.
from fastapi.testclient import TestClient

from app.domain import decide, ncr_from_inspection, RuleError
from app.main import app
from app.seed import seed
from app.main import mutate
import pytest


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("VISUREX_DB", str(tmp_path / "demo.sqlite"))
    return TestClient(app)


def test_seed_loads(client):
    state = seed()
    assert len(state["lots"]) == 16
    assert sum(lot["status"] == "On hold" for lot in state["lots"].values()) == 2
    assert len(state["queue"]) == 4
    assert client.get("/welcome").text.count("Sign in as") == 5
    assert client.post("/signin/owner").status_code == 200


def test_roles_permissions(client):
    client.post("/signin/inspector")
    assert client.get("/reports").status_code == 403
    assert client.post("/action/sort/L-111").status_code == 409
    assert client.post("/action/recipe-create/W-12").status_code == 409
    assert client.post("/action/reset/demo").status_code == 409
    client.post("/signin/lead")
    assert client.post("/action/recipe-create/W-12",data={"note":"Sample v4"}).status_code == 200
    assert client.post("/action/recipe-approve/W-12").status_code == 409
    client.post("/signin/owner")
    assert client.post("/action/recipe-approve/W-12").status_code == 200


@pytest.mark.parametrize(("defects","expected"),[(1,"Accepted"),(2,"On hold")])
def test_lot_rule(defects,expected):
    state = seed()
    lot = state["lots"]["L-115"]
    lot["pieces"] = [{"call":"Defect" if i < defects else "Okay","tag":"Manual"} for i in range(32)]
    decide(state,"L-115","inspector")
    assert lot["status"] == expected


def test_decision_blocked_until_flags_confirmed():
    state = seed()
    lot = state["lots"]["L-115"]
    lot["pieces"] = [{"call":"Okay","tag":"Manual"} for _ in range(31)] + [{"call":None,"tag":"Look here"}]
    with pytest.raises(RuleError,match="flags"):
        decide(state,"L-115","inspector")
    lot["pieces"][-1]["call"]="Waiting"
    state["waiting"].append({"id":2,"lot":"L-115","piece":31})
    with pytest.raises(RuleError,match="waiting"):
        decide(state,"L-115","inspector")


def test_ncr_closes_on_reinspection():
    state = seed()
    lot = state["lots"]["L-111"]
    lot["status"] = "Sorting"
    key = ncr_from_inspection(state,"L-111",[119,1,0],"lead")
    assert state["ncrs"][key]["status"] == "Draft"
    with pytest.raises(RuleError):
        mutate(state,"lead","submit-ncr",key,{})
    mutate(state,"lead","submit-ncr",key,{"confirm":"yes","containment":"Isolate"})
    mutate(state,"lead","contain",key,{})
    path = mutate(state,"lead","reinspect",key,{})
    code = path.split("/")[-1]
    assert state["ncrs"][key]["status"] == "Containment"
    mutate(state,"inspector","capture",code,{})
    mutate(state,"inspector","record",code,{"call":"Okay","confirmed":"yes"})
    decide(state,code,"inspector")
    assert state["ncrs"][key]["status"] == "Closed"
    events = state["ncrs"][key]["history"]
    assert [event["status"] for event in events] == ["Draft", "Open", "Containment", "Closed"]
    assert [event["who"] for event in events] == ["Meera", "Meera", "Meera", "Kiran"]
    assert all(event["when"].endswith("UTC") for event in events)
