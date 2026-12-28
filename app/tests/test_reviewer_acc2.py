"""Accuracy v2 (pre-registered rebuild): generator checks and pages, from a SYNTHETIC fixture only.

tests/fixtures/accuracy_v2/phaseB_results.json holds fake numbers. It is read by these tests through
explicit paths and never copied to experiments/ or into the served results.json.
"""
import copy
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).parent))
from app.main import app
from app.visurex_app.reviewer import load_results
from test_reviewer_t_b11 import check_numbers, collect, section, with_results
from test_site_rules import CLAIMS, Visible

spec = importlib.util.spec_from_file_location("build_results_json", ROOT / "app/scripts/build_results_json.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)
FIX = "app/tests/fixtures/accuracy_v2/phaseB_results.json"


def get(path):
    return TestClient(app).get(path).text


def visible(text):
    parser = Visible()
    parser.feed(text)
    return " ".join(" ".join(parser.text).split())


def fixture_values():
    return collect(gen.accuracy_v2, "0" * 40, path=FIX)


def broken(tmp_path, change):
    data = json.loads((ROOT / FIX).read_text(encoding="utf-8"))
    change(data)
    path = tmp_path / "phaseB_results.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return str(path)


# ---- generator ---------------------------------------------------------------

def test_fixture_is_marked_synthetic_and_not_served():
    data = json.loads((ROOT / FIX).read_text(encoding="utf-8"))
    assert data["_comment"].startswith("SYNTHETIC TEST FIXTURE")
    assert not (ROOT / gen.ACC2_JSON).exists() or "SYNTHETIC" not in (ROOT / gen.ACC2_JSON).read_text()
    assert "SYNTHETIC" not in (ROOT / "app/visurex_app/reviewer/results.json").read_text()


def test_reader_recomputes_counts_bounds_and_macro():
    v = fixture_values()
    assert v["acc2.status"]["value"] == "done"
    assert v["acc2.visa_report.label"]["value"] == "CONFIRM" and v["acc2.mvtec_ad2_partial.label"]["value"] == "PARTIAL"
    assert v["acc2.visa_report.cat.candle.caught"]["value"] == 45
    assert v["acc2.visa_report.cat.candle.recall_lb95"]["value"] == pytest.approx(gen.lower_bound(45, 50), abs=1e-12)
    assert v["acc2.mvtec_ad.cat.screw.missed"]["value"] == 39
    # Pooled counts and their bounds over the categories.
    assert (v["acc2.visa_report.caught"]["value"], v["acc2.visa_report.n_defect"]["value"]) == (116, 150)
    assert v["acc2.visa_report.recall_lb95"]["value"] == pytest.approx(gen.lower_bound(116, 150), abs=1e-12)
    assert v["acc2.visa_report.fa_ub95"]["value"] == pytest.approx(gen.upper_bound(9, 150), abs=1e-12)
    assert v["acc2.visa_report.macro_auroc"]["value"] == pytest.approx((.951 + .802 + .902) / 3)
    assert v["acc2.visa_report.cat.candle.oracle_recall_at_5fa"]["label"] == "oracle"
    assert v["acc2.visa_report.seeds"]["value"] == 3 and v["acc2.visa_report.claim_allowed"]["value"] == "no"
    assert v["acc2.mvtec_ad2_partial.n_missing"]["value"] == 1  # the NOT_RUN entry is left out
    assert v["acc2.run_commit"]["value"] == "0fa4e0fa" * 5 and "acc2.oracle_note" in v
    assert "acc2.visa_report.cat.pcb1.pixel_auroc" not in v and v["acc2.visa_report.cat.candle.aupro"]["value"] == .802  # optional fields stay optional
    assert v["acc2.visa_report.pred_auroc"]["within"] == "no" and v["acc2.visa_report.pred_auroc"]["display"] == "0.900–0.940"
    assert v["acc2.mvtec_ad.pred_auroc"]["value"] == .97 and "within" not in v["acc2.mvtec_ad.pred_auroc"]


def test_two_sided_interval_matches_beta_quantiles():
    lo, hi = gen.cp_two_sided(41, 50)
    assert 0.68 < lo < 0.72 and 0.90 < hi < 0.93


CAT = lambda d, ds, c: d["datasets"][ds]["categories"][c]
SEED0 = lambda d, ds, c, f: CAT(d, ds, c)[f]["per_seed"][0]


@pytest.mark.parametrize("change, message", [
    (lambda d: SEED0(d, "visa_report", "candle", "recall_at_threshold").update(cp95=[.80, .99]), "cp95"),
    (lambda d: SEED0(d, "ksdd2", "ksdd2", "fa").update(value=.5), "value"),
    (lambda d: SEED0(d, "mvtec_ad", "screw", "recall_at_threshold").update(n=120), "expected n"),
    (lambda d: CAT(d, "mvtec_ad", "screw")["recall_at_threshold"].update(mean=.9), "mean of seeds"),
    (lambda d: CAT(d, "mvtec_ad", "screw")["image_auroc"].update(mean=.95), "mean of its seeds"),
    (lambda d: d["datasets"]["visa_report"]["macro"].update(image_auroc_mean=.95), "macro"),
    (lambda d: d["datasets"]["visa_report"]["macro"]["pooled_recall_seed0"].update(count=117), "pooled"),
    (lambda d: d["datasets"]["mvtec_ad"].update(label="TUNING"), "label"),
    (lambda d: d["datasets"].update(other=d["datasets"]["ksdd2"]), "unknown"),
    (lambda d: d.update(code_commit="not a hash"), "hex"),
])
def test_validation_fails_loudly(tmp_path, change, message):
    with pytest.raises(ValueError, match=message):
        collect(gen.accuracy_v2, "0" * 40, path=broken(tmp_path, change))


def test_missing_file_adds_nothing():
    assert collect(gen.accuracy_v2, "0" * 40, path="app/tests/fixtures/accuracy_v2/absent.json") == {}


def test_real_file_reads_as_reported():
    v = load_results()
    d = lambda k: v["acc2." + k]["display"]
    assert (d("visa_report.label"), d("visa_report.macro_auroc"), v["visa.macro_auroc_k16"]["display"]) == ("CONFIRM", "0.940", "0.896")
    assert (d("visa_report.caught"), d("visa_report.n_defect"), d("visa_report.false_alarms"), d("visa_report.n_good")) == ("458", "600", "15", "482")
    assert d("visa_report.claim_allowed") == "no"
    assert (d("mvtec_ad.label"), d("mvtec_ad.macro_auroc"), d("mvtec_ad.n_categories"), d("mvtec_ad.n_missing")) == ("PARTIAL", "0.985", "9", "6")
    assert "acc2.mvtec_ad.cat.screw.image_auroc" not in v and "acc2.ksdd2.label" not in v
    text = get("/results")
    block = section(text, "acc2")
    check_numbers(text, v)
    seen = visible(block)
    assert "0.896 → 0.940" in seen and "Screw not yet run" in seen and 'data-acc2-label="DEVELOPMENT"' in block
    assert "has not yet scored screw" in visible(section(text, "hard"))
    now = visible(re.search(r'data-cmp="now".*?</ul>', text, re.S).group())
    assert "0.896 → 0.940" in now and "458 of 600" in now and "screw among them" in now and "too few defects for a 90% recall claim" in now


# ---- pages without the file: nothing visible changes -------------------------

def test_pages_without_file_are_unchanged(monkeypatch):
    with_results(monkeypatch, {}, drop=("acc2.",))
    for path in ("/results", "/", "/model", "/sources"):
        text = get(path)
        assert "acc2" not in text and "Accuracy v2" not in visible(text), path


# ---- pages with the synthetic fixture -----------------------------------------

def test_results_section_with_fixture(monkeypatch):
    values = with_results(monkeypatch, fixture_values(), drop=("acc2.",))
    text = get("/results")
    block = section(text, "acc2")
    assert block, "Accuracy v2 section missing"
    assert text.index('id="kconfirm"') < text.index('id="acc2"') < text.index('class="blk resn"')
    check_numbers(text, values)
    seen = visible(block)
    assert "Accuracy v2 (pre-registered rebuild)" in seen
    head = re.search(r"data-acc2-headline.*?</table>", block, re.S).group()
    assert re.findall(r'<tr data-ds="([a-z0-9_]+)"', head) == ["visa_report", "mvtec_ad", "ksdd2", "mvtec_ad2_partial"]
    assert re.findall(r'data-acc2-label="([A-Z]+)"', head) == ["CONFIRM", "DEVELOPMENT", "DEVELOPMENT", "PARTIAL"]
    assert "data-acc2-pred" in block and block.count('data-metric=') == 3
    assert block.count('data-cat=') == 7 and "ORACLE recall at" in seen and "not a deployment threshold" in seen
    for phrase in ("tune split", "development data, not proof", "not the blind score", "not our partner’s parts",
                   "Any claim of 90% recall needs about 300 defects"):
        assert phrase in seen, phrase
    for pattern in CLAIMS:
        assert not re.search(pattern, seen.lower()), pattern
    toc = re.search(r'<nav class="toc".*?</nav>', text, re.S).group()
    assert 'href="#acc2"' in toc
    # Hardest of 15 keeps its marks and shows the screw miss from the file.
    hard = section(text, "hard")
    assert '<g data-cat="screw" data-mark="hard">' in hard and "data-acc2-hard" in hard and "data-acc2-col" in hard
    assert "39 of 119 screw defects still missed" in visible(hard)


def test_overview_model_card_and_sources_with_fixture(monkeypatch):
    values = with_results(monkeypatch, fixture_values(), drop=("acc2.",))
    overview = get("/")
    check_numbers(overview, values)
    best = visible(re.search(r'<p class="best".*?</p>', overview, re.S).group())
    assert re.search(r"Accuracy v2 \(pre-registered rebuild\) on VisA \(report split\) ?: 116 of 150 defects caught", best)
    assert "Screw still misses 39 of 119 defects." in best
    model = get("/model")
    check_numbers(model, values)
    assert model.count("<tr data-acc2=") == 4
    sources = get("/sources")
    assert 'id="g-acc2"' in sources and "Accuracy v2 (pre-registered rebuild)" in sources
