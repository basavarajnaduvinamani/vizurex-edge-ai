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
