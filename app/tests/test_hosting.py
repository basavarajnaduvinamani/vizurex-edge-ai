import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app as hosted_app
from visurex_app.main import create_app
from visurex_app.security import response_headers
from visurex_app.settings import Settings


def test_security_headers(tmp_path):
    for mode in ("demo", "plant"):
        with TestClient(create_app(Settings(mode=mode, data_dir=tmp_path / mode)),
                        base_url="http://localhost") as client:
            headers = client.get("/healthz").headers
            for name, value in response_headers(demo=mode == "demo").items():
                assert headers[name] == value
            assert ("Strict-Transport-Security" in headers) == (mode == "demo")


def test_vercel_config_valid():
    path = Path(__file__).resolve().parents[1] / "vercel.json"
    config = json.loads(path.read_text())
    assert config["framework"] == "fastapi"
    assert config["headers"][0]["source"] == "/(.*)"
    assert {item["key"]: item["value"] for item in config["headers"][0]["headers"]} == response_headers(demo=True)
    assert TestClient(hosted_app).get("/healthz").json()["mode"] == "demo"


def test_welcome_copy_plain():
    result = TestClient(hosted_app).get("/welcome")
    assert result.status_code == 200
    assert "LOT-DEMO-01" in result.text
    assert all(term not in result.text.casefold() for term in ("anomaly", "auroc", "confidence"))
