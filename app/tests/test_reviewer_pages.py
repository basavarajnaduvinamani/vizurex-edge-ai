import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from fastapi.testclient import TestClient
from app.main import app

STATIC = Path(__file__).resolve().parents[1] / "visurex_app/static"


def test_results_claims_and_order():
    text=TestClient(app).get("/results").text
    for value in ("0.956","0.83","0.63","bf4c170","We do not claim"):
        assert value in text
    assert text.index(">0.83<")<text.index(">0.956<")
    assert "Miss" in text
    assert 'data-claims="not"' in text
    for line in ("Any result on real plant parts", "Latency on the target laptop or phone", "That the conveyor exists"):
        assert line in text


def test_results_path_to_factory_data():
    text=TestClient(app).get("/results").text
    path=re.search(r'<ol class="path">.*?</ol>',text,re.S).group()
    steps=re.findall(r"<li>.*?</li>",path,re.S)
    assert len(steps)==3
    assert "KolektorSDD2" in steps[0] and "Queued" in steps[0] and "Running" not in path
    assert "Partner plant parts" in steps[1] and "January" in steps[1]
    assert "piece" in steps[2] and "January–March" in steps[2]
    assert "Real plant screws" not in text and "This week" not in text


def test_results_links_are_built_from_source_commit():
    text=TestClient(app).get("/results").text
    links=re.findall(r'href="(https://github\.com/[^"]+/blob/[^"]+)"',text)
    assert links and all(re.search(r"/blob/[0-9a-f]{40}/",link) for link in links)


def test_landing_is_light():
    text=TestClient(app).get("/").text
    assert "not built" in text
    assert ".onnx" not in text
    assert "ort.min" not in text
    assert 'loading="lazy"' in text
    for src in re.findall(r'<script[^>]*src="([^"]+)"',text):
        assert src.startswith("/static/reviewer/") and src.endswith(".mjs")
        assert (STATIC / src.removeprefix("/static/")).stat().st_size < 10_000
    assert not re.search(r"<script(?![^>]*src)",text)
    assert "Play sequence" in text
