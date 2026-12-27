import json
import re
import shutil
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.main import app
from app.visurex_app.reviewer import demo_pack

PACK = demo_pack.PACK_DIR


@pytest.fixture
def pack(tmp_path, monkeypatch):
    """A fixture copy of the demo pack (JSON + full-size images) that tests may change."""
    folder = tmp_path / "pack"
    folder.mkdir()
    for path in PACK.iterdir():
        if path.suffix in (".json", ".jpg", ".png"):
            shutil.copy(path, folder / path.name)
    monkeypatch.setattr(demo_pack, "PACK_DIR", folder)
    return folder


def get(path="/sample-check"):
    return TestClient(app).get(path)


def test_renders_fixture_pack(pack):
    text = get().text
    assert "Look here: thread top" in text
    assert re.search(r'<img id="vimg" src="/static/demo/mvtec_screw/thread_top_000_overlay_768\.webp"', text)
    assert ">11058928<" in text
    assert "k=" in text and ">448<" in text and ">16<" in text
    assert "Exploratory model, not the claimed baseline" in text
    assert "VisureX advises; the inspector decides" in text
    assert "Latency: not yet measured" in text and "precomputed" in text
    # Misses are shown, not hidden.
    assert text.count(">Missed<") >= 3


def test_no_onnx_before_click(pack):
    text = get().text
    assert ".onnx" not in text and "ort.min" not in text and "scorer.mjs" not in text
    assert not re.search(r'<link[^>]+rel="?(preload|modulepreload|prefetch)"?[^>]+(onnx|ort|scorer)', text)
    assert re.findall(r'<script[^>]*src="([^"]+)"', text) == ["/static/reviewer/tryit.mjs"]
    module = (Path(demo_pack.__file__).parents[1] / "static/reviewer/tryit.mjs").read_text()
    # The only import is dynamic, inside the click handler.
    assert not re.search(r"^import ", module, re.M)
    assert "import('/static/scorer.mjs')" in module


def test_server_rendered_sample_without_js(pack):
    text = get("/sample-check?sample=scratch_head_000&view=img").text
    visible = re.search(r'<div class="rsample" data-for="scratch_head_000">.*?</div>', text, re.S).group()
    assert "Looks normal" in visible
    assert 'src="/static/demo/mvtec_screw/scratch_head_000_768.webp"' in text
    assert "Near miss:" in text


def test_hash_mismatch_shows_error(pack):
    row = json.loads((pack / "thread_top_000.json").read_text())
    row["original_sha256"] = "0" * 64
    (pack / "thread_top_000.json").write_text(json.dumps(row))
    text = get().text
    assert "Demo pack failed its hash check" in text
    assert "Look here: thread top" not in text and 'id="vimg"' not in text


def test_matching_hash_passes(pack):
    import hashlib
    row = json.loads((pack / "thread_top_000.json").read_text())
    row["original_sha256"] = hashlib.sha256((pack / row["original"]).read_bytes()).hexdigest()
    (pack / "thread_top_000.json").write_text(json.dumps(row))
    assert "Look here: thread top" in get().text


def test_missing_pack_shows_pending(tmp_path, monkeypatch):
    monkeypatch.setattr(demo_pack, "PACK_DIR", tmp_path / "missing")
    text = get().text
    assert "Demo pack pending" in text
    assert "washer" not in text.lower()


def test_classic_page_still_reachable():
    response = get("/sample-check?engine=stub")
    assert response.status_code == 200
    assert str(response.url).endswith("/sample-check/classic?engine=stub")
    assert "data-sample-scoring" in response.text
