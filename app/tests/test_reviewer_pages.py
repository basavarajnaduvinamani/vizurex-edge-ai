import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from fastapi.testclient import TestClient
from app.main import app

STATIC = Path(__file__).resolve().parents[1] / "visurex_app/static"


def test_results_claims_and_order():
    text=TestClient(app).get("/results").text
    for value in ("95.6%","83.0%","62.7%","bf4c170","We do not claim"):
        assert value in text
    bench = text.index('id="benchmark"')
    assert text.index(">83.0%<", bench) < text.index(">95.6%<", bench)
    assert "Miss" in text
    assert 'data-claims="not"' in text
    for line in ("Any result on real plant parts", "Latency on the target laptop or phone", "That the conveyor exists"):
        assert line in text


def test_results_path_to_factory_data():
    text=TestClient(app).get("/results").text
    path=re.search(r'<ol class="path">.*?</ol>',text,re.S).group()
    steps=re.findall(r"<li>.*?</li>",path,re.S)
    assert len(steps)==3
    from app.visurex_app.reviewer import load_results
    status=load_results()["ksdd2.status"]
    # The chip reads ksdd2.status from results.json (Queued / Running / Done).
    assert "KolektorSDD2" in steps[0] and f'data-src="ksdd2.status">{status["display"]}<' in steps[0]
    assert status["display"] in ("Queued","Running","Done")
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
    # Only the hero image loads eagerly; any other image on the Overview is lazy.
    for img in re.findall(r'<img[^>]*>', text):
        assert 'fetchpriority="high"' in img or 'loading="lazy"' in img, img
    for src in re.findall(r'<script[^>]*src="([^"]+)"',text):
        # T-B15: versioned with ?v=<content hash> so /static can be cached as immutable.
        assert src.startswith("/static/reviewer/") and src.split("?v=")[0].endswith(".mjs")
        assert (STATIC / src.split("?v=")[0].removeprefix("/static/")).stat().st_size < 10_000
    assert not re.search(r"<script(?![^>]*src)",text)
    assert "Play sequence" in text


def test_evidence_requirements_and_manual_checks():
    import json
    from app.visurex_app.reviewer import load_results
    text=TestClient(app).get("/evidence").text
    values=load_results()
    assert f'data-src="evidence.assist_defective">{values["evidence.assist_defective"]["display"]}<' in text
    assert f'data-src="evidence.assist_good">{values["evidence.assist_good"]["display"]}<' in text
    assert ">29</data><span class=\"sl\"> / </span><data value=\"29\"" in text
    assert "Trust is earned per check" in text and "One miss or one false alarm" in text
    # One checks vocabulary: the rows are SCREW_CHECKS, the same list Try it step 1 registers.
    from app.visurex_app.routes.reviewer import SCREW_CHECKS
    rows=re.findall(r'<tr data-check="real" data-key="(\w+)">(.*?)</tr>',text,re.S)
    assert [key for key,_ in rows]==[key for key,_ in SCREW_CHECKS] and len(rows)==5
    for (_,row),(_,name) in zip(rows,SCREW_CHECKS):
        assert name in row and "Manual" in row and "Assisting" not in row
    assert "checks" not in json.loads((STATIC.parent/"reviewer/checks.json").read_text())
    bench=re.search(r'<tr data-check="benchmark">(.*?)</tr>',text,re.S).group(1)
    assert "Benchmark only" in bench and 'href="/results"' in bench
    # T-B14: no exit to the old demo from the reviewer build.
    assert "/reviewer/enter" not in text and "Enter as reviewer" not in text
    assert "You have finished the review" in text


def test_reviewer_css_respects_reduced_motion():
    css=(STATIC/"reviewer.css").read_text()
    assert "@media (prefers-reduced-motion:reduce)" in css
    # Keyframes exist only for visitors who did not ask for reduced motion.
    first=css.index("@keyframes")
    assert css.rfind("prefers-reduced-motion:no-preference)",0,first)>css.rfind("}\n}",0,first)
