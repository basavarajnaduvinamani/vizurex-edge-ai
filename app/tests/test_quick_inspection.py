import re

from fastapi.testclient import TestClient

from app.main import app


def test_quick_inspection_requires_retake_and_keeps_history(tmp_path, monkeypatch):
    monkeypatch.setenv("VISUREX_DB", str(tmp_path / "quick.sqlite"))
    with TestClient(app) as client:
        home = client.get("/quick-inspection")
        assert home.status_code == 200
        assert all(name in home.text for name in ("Flat washer", "Mounting bracket", "Bushing"))
        result = client.post("/quick-inspection/start", data={"product": "bracket", "scenario": "dark"})
        assert "Retake photo" in result.text
        lot = re.search(r'name="lot" value="([^"]+)"', result.text)[1]
        assert client.post("/quick-inspection/confirm", data={"lot": lot, "verdict": "Okay"}).status_code == 409
        assert "Looks normal" in client.post("/quick-inspection/retake", data={"lot": lot}).text
        assert client.get("/quick-inspection/image/bracket/normal").headers["content-type"] == "image/png"
        recorded = client.post("/quick-inspection/confirm", data={"lot": lot, "verdict": "Defect"})
        assert recorded.status_code == 200
        assert lot in recorded.text and 'data-label="Your decision">Defect' in recorded.text
        assert 'data-label="Photos" class="num">2' in client.get("/quick-inspection").text
        assert client.post("/quick-inspection/confirm", data={"lot": lot, "verdict": "Okay"}).status_code == 409
