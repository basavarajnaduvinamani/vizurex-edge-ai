import hashlib
import importlib.util
import json
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from visurex_app.main import create_app
from visurex_app.settings import Settings

ROOT = Path(__file__).resolve().parents[1]


def payload():
    return {
        "view": "washer", "sample": "washer-scratch",
        "model_sha256": "0" * 64, "recipe_version": 1, "score": 0.6,
        "patch_map": [0.6] * 256, "quality": {"ok": True}, "latency_ms": 1, "stub": True,
    }


def test_browser_score_validation(tmp_path, monkeypatch):
    monkeypatch.setenv("VISUREX_DB", str(tmp_path / "sample.sqlite"))
    with TestClient(app) as client:
        assert client.post("/sample-score", json=payload()).json()["kind"] == "look_here"
        for change in ({"model_sha256": "f" * 64}, {"score": "NaN"}, {"patch_map": [0.6] * 255},
                       {"patch_map": ["Infinity"] * 256}, {"recipe_version": 2}):
            assert client.post("/sample-score", json=payload() | change).status_code == 422


def test_plant_rejects_client_scores(tmp_path):
    with TestClient(create_app(Settings(mode="plant", data_dir=tmp_path)), base_url="http://localhost") as client:
        assert client.post("/sample-score", json=payload()).status_code == 403


def test_demo_pack_hashes(tmp_path):
    source = ROOT / "scripts" / "fetch_demo_assets.py"
    spec = importlib.util.spec_from_file_location("fetch_demo_assets", source)
    fetch = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fetch)
    data = b"generated-only test fixture"
    member_sha = hashlib.sha256(data).hexdigest()
    archive = tmp_path / "fixture.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("sample.png", data)
        bundle.writestr("manifest.json", json.dumps({"files": {"sample.png": member_sha}}))
    output = tmp_path / "verified"
    fetch.install(archive, fetch.sha256(archive), output)
    assert (output / "sample.png").read_bytes() == data
    local = ROOT / "visurex_app" / "static" / "demo-pack"
    if local.is_dir():
        manifest = json.loads((local / "manifest.json").read_text())
        for name, expected in manifest["files"].items():
            assert fetch.sha256(local / name) == expected
