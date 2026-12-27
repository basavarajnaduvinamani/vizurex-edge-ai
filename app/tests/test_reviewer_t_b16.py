"""T-B16: integration of the merged industry assets (part A) and the new tools (part B)."""
import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).parent))
from app.main import app
from app.visurex_app.reviewer import demo_pack, load_results
from app.visurex_app.routes import reviewer as routes
from test_reviewer_t_b11 import collect, with_results, LIVE_FIX, live_pack  # noqa: F401 (fixture)
from test_site_rules import DEMO_PEOPLE, Visible, denied, words

spec = importlib.util.spec_from_file_location("build_results_json", ROOT / "app/scripts/build_results_json.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)
MODEL = ROOT / "app/visurex_app/static/demo/mvtec_screw/model"


def get(path):
    return TestClient(app).get(path).text


# ---- A1. no path, address or command from a data file is ever shown ---------

def test_plain_label_drops_paths_and_commands():
    for bad in ("C:\\Users\\someone\\x", "/home/someone/run", "a@b.c", "python measure.py --worker ort_cpu", "x" * 81):
        assert gen.plain_label(bad) == "", bad
    for good in ("torch_cuda", "NVIDIA GeForce GTX 1650", "12th Gen Intel(R) Core(TM) i5-12450H", "full_pool_448"):
        assert gen.plain_label(good) == good


def test_latency_reads_only_numbers_and_short_labels(tmp_path, monkeypatch):
    path = tmp_path / "lat.csv"
    path.write_text("device,runtime,hardware,p50_ms,p95_ms,runs,warmup,scope\n"
                    "CPU,C:\\Users\\someone\\venv\\python.exe,/home/someone/cpu,10.5,12.0,200,20,dev laptop\n", encoding="utf-8")
    monkeypatch.setattr(gen, "ROOT", tmp_path)
    keys = collect(gen.latency, "lat.csv")
    assert keys["latency.cpu.p50_ms"]["value"] == 10.5
    assert not any(k.endswith((".runtime", ".hardware")) for k in keys)
    assert "someone" not in json.dumps(keys)


def test_real_results_carry_no_path_or_person():
    text = (ROOT / "app/visurex_app/reviewer/results.json").read_text(encoding="utf-8")
    assert not denied(text) and "Users\\\\" not in text and "/home/" not in text
    explorer = (ROOT / "app/visurex_app/reviewer/explorer.json").read_text(encoding="utf-8")
    assert not denied(explorer) and "Users" not in explorer


def test_latency_card_is_an_honest_box_on_results():
    text = get("/results")
    block = re.search(r'<section class="blk lat".*?</section>', text, re.S).group()
    assert 'data-claims="not"' in block and "Development laptop, scoring only, not end-to-end capture" in block
    parser = Visible()
    parser.feed(text)
    for name in DEMO_PEOPLE:
        assert name not in words(" ".join(parser.text))


# ---- A2. live run: the browser parity gate --------------------------------

def test_browser_parity_file_is_the_harness_output():
    data = json.loads((MODEL / "browser_parity.json").read_text(encoding="utf-8"))
    assert data["command"] == "node app/scripts/live_parity.mjs" and data["bar"] == 0.001
    assert {r["sample"] for r in data["rows"]} == {r["sample"] for r in json.loads((MODEL / "parity.json").read_text())["rows"]}


def test_live_button_follows_the_browser_parity_result():
    values = load_results()
    ok = values["live.browser_parity_ok"]["value"] == "true"
    text = get("/try?step=5")
    assert ("data-live-run" in text) == ok
    if not ok:
        # Past the bar on the served images: the button stays hidden; the replay is unchanged.
        assert values["live.browser_max_diff"]["value"] > values["live.parity_limit"]["value"]
        assert "live.mjs" not in text and "Replay of a recorded run — no live model" in text


def test_live_hidden_when_browser_parity_fails(live_pack, monkeypatch, tmp_path):
    model = tmp_path / "fix"
    shutil.copytree(LIVE_FIX, model)
    bp = json.loads((model / "browser_parity.json").read_text())
    bp["rows"][0]["live"] += 0.002
    (model / "browser_parity.json").write_text(json.dumps(bp))
    monkeypatch.setattr(gen, "ROOT", tmp_path)
    monkeypatch.setattr(gen, "source_commit", lambda path: "0" * 40)
    values = with_results(monkeypatch, collect(gen.live, "fix"))
    assert values["live.parity_ok"]["value"] == "true" and values["live.browser_parity_ok"]["value"] == "false"
    assert "data-live-run" not in get("/try?step=5")
    (model / "browser_parity.json").unlink()
    values = with_results(monkeypatch, collect(gen.live, "fix"), drop=("live.",))
    assert "live.browser_parity_ok" not in values and "data-live-run" not in get("/try?step=5")


def test_model_path_stays_out_of_the_blind_markup(live_pack, monkeypatch):
    with_results(monkeypatch, collect(gen.live, "app/tests/fixtures/live_model"))
    text = get("/try?step=5")
    head, flow = text.split('<div id="flow"', 1)
    assert '<meta name="vx-live-model" content="/static/demo/mvtec_screw/model/">' in head
    assert "data-live-run" in flow and "/static/demo/mvtec_" not in flow
