"""T-B12: reviewer panel fixes (honesty, one trust ladder, sources, blind inspector check, phone)."""
import csv
import math
import re
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from markupsafe import escape

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from app.main import app
from app.visurex_app.reviewer import load_results
from app.visurex_app.routes import reviewer as routes

LADDER = ["Manual", "Collecting", "Shadowing", "Assisting"]


def get(path):
    response = TestClient(app).get(path)
    assert response.status_code == 200, path
    return response.text


def visible(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text))


def test_clopper_pearson_bounds_are_generated_not_typed():
    values = load_results()
    lb, ub = values["evidence.assist_recall_lb95"], values["evidence.assist_fa_ub95"]
    assert lb["source"].startswith("rule:Clopper-Pearson") and ub["source"].startswith("rule:Clopper-Pearson")
    assert lb["inputs"] == {"x": 29, "n": 29, "confidence": 0.95}
    assert ub["inputs"] == {"x": 0, "n": 59, "confidence": 0.95}
    # Exact one-sided 95% bounds when x = n and x = 0.
    assert math.isclose(lb["value"], 0.05 ** (1 / 29), abs_tol=1e-9)
    assert math.isclose(ub["value"], 1 - 0.05 ** (1 / 59), abs_tol=1e-9)
    # Rounded the safe way: the lower bound down, the upper bound up.
    assert lb["display"] == "90%" and ub["display"] == "5%"


def test_prereg_model_line_comes_from_the_confirmatory_rows():
    values = load_results()
    path = ROOT / values["prereg.model_px"]["source"]
    rows = [r for r in csv.DictReader(path.open(encoding="utf-8")) if r["size"] == "448" and r["k"] == "8"]
    assert values["prereg.model_px"]["display"] == rows[0]["size"]
    assert values["prereg.model_k"]["display"] == rows[0]["k"]
    assert values["prereg.model_rotation"]["display"] == ("rotation" if rows[0]["rotation"] == "True" else "no rotation")
    assert values["prereg.run_commit"]["value"] == rows[0]["execution_commit"]
    text = get("/results")
    line = re.search(r'<p class="prc-m" data-prereg-model>.*?</p>', text, re.S).group()
    assert "ViT-S/" in line and "PREREG commit" in line and "run commit" in line
    assert f'/commit/{values["prereg.run_commit"]["value"]}"' in line and f'/commit/{values["prereg.commit"]["value"]}"' in line


def test_exploratory_caveat_is_honest():
    values = load_results()
    caveat = values["probe.screw_auroc_vits448_k16"]["caveat"]
    assert caveat == "Settings (448 px, k=16) chosen after the published run; threshold still set on train-good images."
    text = visible(get("/results"))
    assert "post-hoc" not in text.replace("post-hoc, for exploration", "").lower().replace("post-hoc positions", "")
    assert "Settings ( 448 px, k= 16 ) chosen after the published run; threshold still set on train-good images." in text
    assert "Published, not ours" not in text


def test_one_trust_ladder_everywhere():
    landing = re.search(r'<span class="ladder">(.*?)</span>', get("/")).group(1)
    assert re.findall(r"<i[^>]*>(\w+)", landing) == LADDER
    assert re.findall(r'data-rung="(\w+)"', get("/try?step=4")) == LADDER
    evidence = get("/evidence")
    assert re.findall(r'<li data-rung="(\w+)"', evidence) == LADDER
    # Same words for each rung on Try it and Evidence.
    for name, note in routes.LADDER_NOTES:
        for page in (get("/try?step=4"), evidence):
            assert str(escape(note)) in page, (name, note)
    assert "Two levels" not in evidence


def test_evidence_explains_the_bar_with_sourced_bounds():
    text = get("/evidence")
    p = re.search(r'<p class="cpnote num" data-cp>.*?</p>', text, re.S).group()
    words = visible(p)
    assert "29 of 29 caught gives a 95% lower bound of at least 90% catch rate" in words
    assert "0 of 59 good flagged gives a 95% upper bound of at most 5% false alarms (Clopper-Pearson)" in words
    assert 'data-src="evidence.assist_recall_lb95"' in p and 'data-src="evidence.assist_fa_ub95"' in p
    assert 'href="/sources#k-evidence.assist_recall_lb95"' in p


def test_evidence_has_one_primary_action():
    text = get("/evidence")
    main = re.search(r"<main.*?</main>", text, re.S).group()
    assert len(re.findall(r'class="btn pri"', main)) == 1
    header = re.search(r"<header.*?</header>", text, re.S).group()
    # The header names where the reviewer is; the page's one action is "Finish review" at the end.
    assert 'class="btn' not in header and "Reviewer tour · 4 of 4" in header
    assert len(re.findall(r'>Finish review', text)) == 1


@pytest.mark.parametrize("route", ["/", "/evidence", "/try?step=5"])
def test_heat_legend_reads_patch_score(route):
    text = get(route)
    assert "Patch score: low <i></i> high" in text and "Above threshold" not in text


def test_step1_views_per_piece():
    assert "Views per piece 4 on the rig · 1 in this MVTec sample" in visible(get("/try?step=1"))


def test_overview_hero_shows_what_it_catches():
    # Tone pass: the hero leads with catches; the near miss lives in the blind check and on /results.
    text = get("/")
    values = load_results()
    strip = re.search(r'<div class="catches" data-catches.*?</ul></div>', text, re.S).group()
    for key in ("defects.n_full", "defects.n_types", "acc2.visa_report.caught", "acc2.visa_report.false_alarms",
                "fewshot.mvtec_ad.k1", "cpulat.p95_ms"):
        assert f'data-src="{key}">{values[key]["display"]}<' in strip, key
    for li in re.findall(r"<li data-src-scope.*?</li>", strip, re.S):
        assert 'class="src"' in li and 'class="rt ' in li
    assert '<figure class="nearmiss"' not in text and "Missed by" not in text
    assert values["tryit.scratch_head_000.score"]["display"] == "0.2125"
    results = get("/results")
    assert 'data-miss="scratch_head_000"' in results and 'id="miss-h"' in results


def test_conveyor_has_no_stray_dot():
    text = get("/")
    conveyor = re.search(r'<svg class="conveyor".*?</svg>', text, re.S).group()
    rollers = [int(x) for x in re.findall(r'<circle cx="(\d+)" cy="95"', conveyor)]
    # Evenly spaced and symmetric inside the 0-1000 belt.
    gaps = {b - a for a, b in zip(rollers, rollers[1:])}
    assert len(gaps) == 1 and rollers[0] == 1000 - rollers[-1]
    # Parts on the belt use the symbol without the dash-dot centre line (it broke into dots at this size).
    assert '#boltS' not in conveyor and '#boltC' in conveyor
    boltc = re.search(r'<symbol id="boltC".*?</symbol>', text, re.S).group()
    assert "stroke-dasharray" not in boltc


def test_sources_page_lists_every_key():
    values = load_results()
    text = get("/sources")
    for key in values:
        assert f'id="k-{key}"' in text, key
    assert routes.source_url(values, "evidence.assist_defective") == "/sources#k-evidence.assist_defective"
    assert routes.source_url(values, "screw.auroc_k8").startswith(routes.REPOSITORY_URL + "/blob/")


@pytest.mark.parametrize("route", ["/", "/results", "/try?step=5", "/evidence", "/sources"])
def test_footer_links_to_all_sources(route):
    footer = re.search(r"<footer.*?</footer>", get(route), re.S).group()
    assert 'href="/sources"' in footer
