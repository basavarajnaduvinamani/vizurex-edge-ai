# The original demo sign-in remains at /welcome.
import re
from pathlib import Path

from fastapi.testclient import TestClient

from visurex_app.main import create_app
from visurex_app.settings import Settings

ASSETS = Path(__file__).resolve().parents[1] / "visurex_app"


def test_demo_band_only_in_demo(tmp_path):
    for mode in ("demo", "plant"):
        with TestClient(create_app(Settings(mode=mode, data_dir=tmp_path / mode)), base_url="http://localhost") as client:
            response = client.get("/welcome" if mode == "demo" else "/")
            assert response.status_code == 200
            assert ("data-demo-band" in response.text) == (mode == "demo")
            assert 'href="#main-content"' in response.text
            for asset in ("tokens.css", "app.css"):
                assert client.get(f"/static/{asset}").status_code == 200


def test_static_has_no_external_urls():
    for path in ASSETS.rglob("*"):
        if path.suffix not in {".css", ".js", ".mjs", ".html"}:
            continue
        if path.name == "htmx.min.js" or path.parent.name == "ort":
            continue
        text = path.read_text(encoding="utf-8")
        if path.name == "demo_about.html":
            text = re.sub(r'<a href="https://[^"]+">', "<a>", text)
        assert not re.search(r"https?://", text), path
        if path.suffix == ".html":
            markup = re.sub(r"{%.*?%}|{{.*?}}", "", text, flags=re.S)
            assert not re.search(r"<style\b|\sstyle=|\son\w+=", markup), path
