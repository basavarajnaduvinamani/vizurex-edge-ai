"""T-B18: round-3 reviewer panel fixes (three OC curves, footer sources, 100%, phone tables and chart,
Results table of contents and folds, phone nav labels, model stamp, every pre-registered seed, simulator line)."""
import csv
import re
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from app.main import app
from app.visurex_app.reviewer import load_results, sampling
from app.visurex_app.routes import reviewer as rv


def get(path):
    response = TestClient(app).get(path)
    assert response.status_code == 200, path
    return response.text


# ---- 1. three OC curves ------------------------------------------------------------------------

def test_reviewed_rate_clears_false_alarms_and_lets_misses_escape():
    assert sampling.observed_rate_reviewed(0.02, 0.7) == 0.02 * 0.7
    assert sampling.observed_rate_reviewed(0, 0.7) == 0
    n, ac, r, f = 200, 5, 0.727, 0.027
    for p in (0.005, 0.02, 0.04):
        perfect = sampling.accept_probability(p, n, ac)
        review = sampling.accept_probability(sampling.observed_rate_reviewed(p, r), n, ac)
        flags = sampling.accept_probability(sampling.observed_rate(p, r, f), n, ac)
        # Reviewing flags accepts bad lots more often than a perfect look; counting flags as rejects less often.
        assert review >= perfect >= flags


def test_oc_svg_draws_three_curves_in_both_boxes():
    for box in (sampling.OC_BOX, sampling.OC_BOX_SM):
        oc = sampling.oc_svg(200, 5, 0.727, 0.027, box)
        assert {"perfect", "seen", "review"} <= set(oc) and oc["review"].startswith("M")
        assert len(oc["review_points"]) == len(oc["points"])
        assert oc["data_box"] == ",".join(str(box[k]) for k in "WHLRTB")
    # The phone chart is drawn at least 300 px tall at 390 px (viewBox shown at about 350 px wide).
    assert sampling.OC_BOX_SM["H"] * 350 / sampling.OC_BOX_SM["W"] >= 300


def test_sampling_page_explains_each_curve_and_keeps_the_banner():
    text = get("/sampling")
    assert "VisureX changes who looks at a sampled piece, never n or Ac." in text
    assert text.count('data-curve="review"') == 2 and text.count('data-curve="seen"') == 2
    assert 'class="oc-lg"' in text and 'class="oc-sm"' in text
    ocx = re.search(r'<ul class="ocx".*?</ul>', text, re.S).group()
    assert ocx.count("<li>") == 3
    assert "Perfect inspection." in ocx
    assert "If every VisureX flag counted as a reject (no inspector review)." in ocx
    assert "VisureX flags, inspector reviews flags." in ocx and "p<sub>obs</sub> = p·r</span>" in ocx
    assert "Accepted, inspector reviews flags" in text
    assert 'data-out="aql_review"' in text and 'data-out="good_lot_review"' in text


def test_sampling_numbers_follow_the_formulas():
    values = load_results()
    s = rv.sampling_state(values, "5000", "1.0", "ksdd2")
    r = s["chosen"]["r"]
    n, ac = s["plan"]["n"], s["plan"]["ac"]
    assert s["shown"]["aql_review"] == sampling.pct(sampling.accept_probability(0.01 * r, n, ac))
    assert s["shown"]["good_lot_review"] == "100.0%"


# ---- 2, 3, 4. footer, 100%, Table II-A wrapper ----------------------------------------------------

def test_home_footer_names_the_three_benchmarks_with_sources():
    text = get("/")
    foot = re.search(r'<span data-bench-footer>(.*?)</span> ', text, re.S).group(1)
    plain = re.sub(r"<[^>]+>", "", foot)
    assert plain == "Benchmark numbers from MVTec AD, KolektorSDD2 and VisA (held-out half with Model v2, plus an earlier smoke run)."
    for key in ("mvtec.macro_auroc_k8", "ksdd2.status", "visa.macro_auroc_k16"):
        assert f'title="Source of {key}"' in foot
    assert "MVTec AD (CC BY-NC-SA 4.0)" in text


def test_sampling_says_100_percent_not_one_in_one():
    text = get("/sampling")
    assert " in </span>" not in text and '<span class="u"> in </span>' not in text
    assert 'data-src="text.100_0pct">100.0%</data>' in text  # T-B19: one percentage format on the page
    assert load_results()["text.100_0pct"]["value"] == 1.0


def test_table_ii_a_scrolls_sideways_with_a_hint():
    text = get("/sampling")
    wrap = re.search(r'<div class="tiiaw">.*?<table class="t num tiia"', text, re.S).group()
    assert 'class="scrollhint"' in wrap and 'tabindex="0"' in wrap and 'role="region"' in wrap
    css = (ROOT / "app/visurex_app/static/reviewer.css").read_text()
    assert ".rv .tiias .tiia{min-width:640px}" in css
    assert ".rv .ocf svg.oc-sm{display:block;width:100%;min-height:300px" in css


# ---- 6. Results table of contents and folds -----------------------------------------------------

def test_results_toc_links_to_sections_that_exist():
    text = get("/results")
    toc = re.search(r'<nav class="toc" aria-label="On this page">(.*?)</nav>', text, re.S).group(1)
    targets = re.findall(r'href="#([\w-]+)"', toc)
    assert len(targets) >= 8 and targets[:3] == ["reach", "tested", "prereg"]
    for t in targets:
        assert f'id="{t}"' in text, t
    assert text.index('<nav class="toc"') < text.index('id="prereg"')
    assert "/static/reviewer/toc.mjs" in text
    css = (ROOT / "app/visurex_app/static/reviewer.css").read_text()
    assert ".rv.pg-results main [id]{scroll-margin-top:" in css


def test_results_folds_show_their_headline_number():
    values = load_results()
    text = get("/results")
    for fid, key in (("visa-table", "visa.macro_auroc_k16"), ("latency-details", "latency.gpu_torch.p50_ms"),
                     ("explorer-tool", "explore.screw.caught")):
        block = re.search(rf'<details class="fold" id="{fid}"[^>]*><summary>(.*?)</summary>', text, re.S)
        assert block, fid
        if key in values:
            assert f'data-src="{key}"' in block.group(1), fid
    # Closed by default: no open attribute on any fold.
    assert not re.search(r'<details class="fold"[^>]*\bopen\b', text)


# ---- 7. phone nav ---------------------------------------------------------------------------------

def test_nav_has_a_short_phone_label_and_keeps_the_full_name():
    text = get("/results")
    nav = re.search(r'<nav class="main".*?</nav>', text, re.S).group()
    assert '<span class="nl">Results &amp; method</span><span class="ns" aria-hidden="true">Results</span>' in nav
    assert "/static/reviewer/nav.mjs" in text
    css = (ROOT / "app/visurex_app/static/reviewer.css").read_text()
    assert "nav.main[data-more=end]" in css


# ---- 8. model stamp -------------------------------------------------------------------------------

def test_record_has_a_model_stamp_column_from_results_keys():
    values = load_results()
    text = get("/try/record?d=rrartr")
    assert "<th>Model stamp</th>" in text
    cells = re.findall(r'<td class="mstamp" data-model-stamp>(.*?)</td>', text, re.S)
    assert len(cells) == 6
    plain = re.sub(r"<[^>]+>", "", cells[0]).replace("&nbsp;", " ")
    assert plain == (f"ViT-S/14 · {values['model.pack_img_size']['display']} px · k={values['model.pack_k']['display']}"
                     f" (run {values['model.pack_sha8']['display']})")
    assert plain == "ViT-S/14 · 448 px · k=16 (run 11058928)"
    for key in ("model.pack_img_size", "model.pack_k", "model.pack_sha8"):
        assert f'data-src="{key}"' in cells[0]


# ---- 9. every pre-registered seed -------------------------------------------------------------------

def test_prereg_seeds_come_from_the_confirmatory_rows():
    values = load_results()
    with (ROOT / "experiments/2026-12-27-push/confirmatory.csv").open(encoding="utf-8") as handle:
        rows = [r for r in csv.DictReader(handle) if r["size"] == "448" and r["k"] == "8"]
    for r in rows:
        assert values[f"prereg.seed.{r['seed']}.caught"]["value"] == int(r["caught"])
        assert values[f"prereg.seed.{r['seed']}.caught"]["source"] == "experiments/2026-12-27-push/confirmatory.csv"
    assert [values[f"prereg.seed.{i}.caught"]["value"] for i in range(3)] == [56, 67, 48]
    assert values[f"prereg.seed.{values['prereg.median_seed']['value']}.caught"]["value"] == values["prereg.caught"]["value"]


def test_prereg_card_shows_all_seeds_beside_the_median():
    text = get("/results")
    line = re.search(r'<span class="p prc-seeds" data-prereg-seeds>(.*?)</span>(?=</div>)', text, re.S).group(1)
    plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", line))
    assert plain.startswith("Each seed: 56 (median), 67, 48 of 119")
    for i in range(3):
        assert f'data-src="prereg.seed.{i}.caught"' in line


# ---- 10. simulator takeaway ---------------------------------------------------------------------------

def test_takeaway_only_below_one_percent():
    measured = [(0.727, 0.027)]
    assert rv.ladder_takeaway(0.0009, 0.727, 0.027, measured) == (
        "At today’s measured bounds, a check would not reach Assisting yet; it first needs a higher catch rate or fewer false alarms. The bar is strict on purpose.")
    assert rv.ladder_takeaway(0.0009, 0.5, 0.1, measured).startswith("At these rates, ")
    assert rv.ladder_takeaway(0.01, 0.727, 0.027, measured) == ""
    assert rv.ladder_takeaway(0.5, 0.99, 0.001, measured) == ""


def test_evidence_default_shows_the_takeaway_and_a_good_check_does_not():
    text = get("/evidence")
    tk = re.search(r'<p class="simtk" data-out="takeaway"[^>]*>(.*?)</p>', text, re.S)
    assert tk and "hidden" not in tk.group() .split(">")[0]
    assert tk.group(1) == "At today’s measured bounds, a check would not reach Assisting yet; it first needs a higher catch rate or fewer false alarms. The bar is strict on purpose."
    good = get("/evidence?p=2&r=99.9&f=0.1")
    tk = re.search(r'<p class="simtk" data-out="takeaway"[^>]*>', good).group()
    assert "hidden" in tk
    assert re.search(r'data-measured="[\d.,;]+"', text)
