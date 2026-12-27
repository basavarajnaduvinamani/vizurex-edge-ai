"""T-B11: pre-registered result card, threshold explorer, per-type recall, misses gallery,
KolektorSDD2 Try-it tab, live in-browser run, latency card, speed. Each data-driven part is
tested with its data present (fixtures) and absent (hidden cleanly)."""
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
from app.main import app
from app.visurex_app.reviewer import demo_pack, load_results
from app.visurex_app.routes import reviewer as routes
from test_reviewer_numbers import VisibleNumbers

FIXTURES = Path(__file__).parent / "fixtures"
spec = importlib.util.spec_from_file_location("build_results_json", ROOT / "app/scripts/build_results_json.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)


def collect(fn, *args, **kwargs):
    values = {}

    def add(key, value, display, source, label="published", n="", commit=None, **extra):
        values[key] = dict(value=value, display=display, source=source, source_commit=commit or "0" * 40,
                           n=n, label=label, **extra)
    fn(add, *args, **kwargs)
    return values


def check_numbers(text, values):
    parser = VisibleNumbers(values)
    parser.feed(text)
    match = re.search(r".{0,45}\d.{0,45}", " ".join(parser.text))
    assert match is None, f"Unattributed number: {match.group()}"


def with_results(monkeypatch, extra, drop=()):
    values = {k: v for k, v in load_results().items() if not k.startswith(drop)} if drop else dict(load_results())
    values.update(extra)
    monkeypatch.setattr(routes, "load_results", lambda: values)
    return values


def get(path):
    return TestClient(app).get(path).text


def section(text, cls):
    match = re.search(rf'<section class="blk {cls}".*?</section>', text, re.S)
    return match.group() if match else None


# ---- A. pre-registered result card ----------------------------------------

def test_prereg_card_is_near_the_top_with_counts_and_bounds():
    values = load_results()
    text = get("/results")
    card = section(text, "prc")
    assert card, "pre-registered card missing"
    # Before every other block of results: the first section in <main>.
    assert text.index('class="blk prc"') < text.index('class="blk resn"')
    assert 'data-prereg="miss"' in card and ">Miss<" in card
    for key in ("prereg.caught", "prereg.recall_lb95", "prereg.false_alarms", "prereg.fa_ub95",
                "prereg.bar_caught", "prereg.seeds_passed"):
        assert f'data-src="{key}">{values[key]["display"]}<' in card, key
    assert "Published anyway" in card
    check_numbers(text, values)


def test_prereg_card_hidden_while_pending(monkeypatch):
    with_results(monkeypatch, {"prereg.status": dict(load_results()["prereg.status"], value="pending", display="Pending")})
    text = get("/results")
    assert section(text, "prc") is None
    assert "Pre-registered screw run: running" in text


def test_prereg_bar_keys_come_from_the_preregistration():
    values = load_results()
    for key in ("prereg.bar_caught", "prereg.bar_recall", "prereg.bar_recall_lb", "prereg.bar_fa"):
        assert values[key]["source"] == "experiments/2026-12-27-probe/PREREG.md", key
    assert values["prereg.bar_caught"]["value"] == 108 and values["prereg.seeds"]["value"] == 3
    prereg = (ROOT / "experiments/2026-12-27-probe/PREREG.md").read_text(encoding="utf-8")
    assert ">= 108/119 caught" in prereg and "<= 2/41 good flagged" in prereg


# ---- B/C. threshold explorer, per-type recall, misses gallery -------------

BD = "app/tests/fixtures/breakdown"


@pytest.fixture
def breakdown(monkeypatch):
    box = {}

    def run(add):
        box["explorer"] = gen.breakdown(add, BD)
    keys = collect(run)
    values = with_results(monkeypatch, keys)
    monkeypatch.setattr(routes.reviewer_data, "load_explorer", lambda: box["explorer"])
    return values, box["explorer"]


def test_breakdown_absent_hides_explorer_and_table(monkeypatch):
    monkeypatch.setattr(routes.reviewer_data, "load_explorer", lambda: None)
    text = get("/results")
    assert "data-explorer" not in text and "explorer.mjs" not in text and "data-breakdown" not in text
    assert TestClient(app).get("/results/explorer.json").status_code == 404
    # The misses gallery needs only the demo pack, so it stays.
    block = section(text, "miss")
    assert block and "Per-defect-type recall appears here once its source file is merged." in block
    assert re.findall(r'data-miss="(\w+)"', block) == ["scratch_head_000", "thread_side_000", "manipulated_front_000"]
    check_numbers(text, load_results())


def test_breakdown_reader_picks_try_it_model_and_full_pool(breakdown):
    values, explorer = breakdown
    assert explorer["screw"]["model"] == "ViT-S-14-448 k16" and explorer["screw"]["seed"] == "0"
    assert explorer["ksdd2"]["model"] == "full" and explorer["ksdd2"]["seed"] == "1"
    assert len(explorer["screw"]["scores"]) == 18 and len(explorer["ksdd2"]["scores"]) == 12
    tau = explorer["screw"]["threshold"]
    caught = sum(1 for s, y in explorer["screw"]["scores"] if y and s > tau)
    assert values["explore.screw.caught"]["value"] == caught
    assert values["breakdown.exp.thread_side.seeds"]["value"] == 3
    assert values["breakdown.base.thread_side.seeds"]["value"] == 1


def test_breakdown_present_shows_explorer_and_table(breakdown):
    values, explorer = breakdown
    text = get("/results")
    assert '<script type="module" src="/static/reviewer/explorer.mjs"></script>' in text
    block = section(text, "thx")
    assert re.findall(r'data-ds="(\w+)"', block) == ["screw", "ksdd2"]
    assert "post-hoc, for exploration" in block and "Calibrated threshold, set on train-good images" in block
    for key in ("explore.screw.threshold", "explore.screw.caught", "explore.ksdd2.false_alarms", "explore.ksdd2.fa_rate"):
        assert f'data-src="{key}">{values[key]["display"]}<' in block, key
    # Progressive enhancement: the slider and plot appear only once the module has the data.
    assert re.search(r'class="thx-ctl" hidden', block) and re.search(r'<svg class="thx-plot"[^>]*hidden', block)
    table = re.search(r"<table[^>]*data-breakdown.*?</table>", text, re.S).group()
    assert re.findall(r'data-type="(\w+)"', table) == ["manipulated_front", "scratch_head", "scratch_neck",
                                                      "thread_side", "thread_top"]
    assert 'data-src="breakdown.exp.thread_side.recall_lo"' in table and "Published baseline" in table
    response = TestClient(app).get("/results/explorer.json")
    assert response.status_code == 200 and response.json() == explorer
    check_numbers(text, values)


def test_breakdown_missing_threshold_fails_loudly(tmp_path, monkeypatch):
    folder = tmp_path / "bd"
    folder.mkdir()
    (folder / "screw_scores.csv").write_text("file,label,score\na.png,good,0.1\n", encoding="utf-8")
    monkeypatch.setattr(gen, "ROOT", tmp_path)
    with pytest.raises(ValueError, match="threshold"):
        gen.breakdown(lambda *a, **k: None, "bd")
