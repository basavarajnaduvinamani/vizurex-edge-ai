"""T-B17: VisA (third dataset) smoke-run section on Results, the model card, Sources and the Overview."""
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
from test_site_rules import CLAIMS, Visible, denied

spec = importlib.util.spec_from_file_location("build_results_json", ROOT / "app/scripts/build_results_json.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)
FIX = "app/tests/fixtures/visa"
LABEL = "VisA (Zou et al., ECCV 2022), CC BY 4.0; single seed, not pre-registered; smoke run"


def get(path):
    return TestClient(app).get(path).text


def visible(text):
    parser = Visible()
    parser.feed(text)
    return " ".join(" ".join(parser.text).split())


# ---- generator ---------------------------------------------------------------

def test_reader_with_ci_fixture():
    v = collect(gen.visa, path=f"{FIX}/with_ci/results.csv")
    assert v["visa.n_categories"]["value"] == 3 and v["visa.seeds"]["value"] == 1
    assert v["visa.macro_auroc_k16"]["value"] == pytest.approx((.95 + .74 + .86) / 3)
    assert v["visa.macro_auroc_k8"]["value"] == pytest.approx((.93 + .71 + .86) / 3)
    assert v["visa.hardest"]["value"] == "macaroni2" and v["visa.easiest"]["value"] == "candle"
    assert v["visa.hardest"]["display"] == "Macaroni 2"
    assert v["visa.cat.candle.auroc_ci_lo"]["display"] == "0.910"
    assert v["visa.cat.candle.caught"]["value"] == 62 and v["visa.cat.candle.good"]["value"] == 100
    # Bounds are recomputed from the counts (Clopper-Pearson), not copied from text columns.
    assert v["visa.cat.candle.recall_lb95"]["value"] == pytest.approx(gen.lower_bound(62, 100), abs=1e-9)
    assert v["visa.cat.candle.fa_ub95"]["value"] == pytest.approx(gen.upper_bound(4, 100), abs=1e-9)
    assert v["visa.k16.caught"]["value"] == 112 and v["visa.k16.defects"]["value"] == 300
    assert v["visa.k16.false_alarms"]["value"] == 13 and v["visa.k16.good"]["value"] == 300
    assert all(row["caveat"] == LABEL for k, row in v.items() if "caveat" in row)
    assert all(row["label"] == "exploratory" for row in v.values())


def test_reader_never_copies_text_columns():
    for name in ("with_ci", "no_ci"):
        dump = json.dumps(collect(gen.visa, path=f"{FIX}/{name}/results.csv"))
        for bad in ("Users", "someone", "Someone", "/home/", "python", "benchmark.py", "NVIDIA", "smoke run, not"):
            assert bad not in dump, (name, bad)


def test_reader_without_ci_columns():
    v = collect(gen.visa, path=f"{FIX}/no_ci/results.csv")
    assert "visa.cat.fryum.auroc" in v and not [k for k in v if "auroc_ci" in k]
    assert "visa.macro_auroc_k8" not in v  # no k=8 rows
    assert v["visa.easiest"]["value"] == "chewinggum" and v["visa.hardest"]["value"] == "fryum"


def test_reader_absent_file_adds_nothing():
    assert collect(gen.visa, path=f"{FIX}/missing/results.csv") == {}


def test_reader_rejects_unknown_category(tmp_path, monkeypatch):
    (tmp_path / "r.csv").write_text("category,k,seed,image_auroc,caught,defects,false_alarms,good\n"
                                    "C:\\Users\\x,16,0,0.9,1,2,0,2\n", encoding="utf-8")
    monkeypatch.setattr(gen, "ROOT", tmp_path)
    with pytest.raises(ValueError):
        collect(gen.visa, path="r.csv")


def test_real_results_have_visa_with_sources():
    values = load_results()
    assert values["visa.n_categories"]["value"] == 12
    keys = [k for k in values if k.startswith("visa.")]
    assert all(values[k]["source"] == gen.VISA_CSV for k in keys)
    assert all(re.fullmatch(r"[0-9a-f]{40}", values[k]["source_commit"]) for k in keys)
    dump = json.dumps({k: values[k] for k in keys})
    assert "Users" not in dump and "GeForce" not in dump and not denied(dump)


# ---- pages -------------------------------------------------------------------

def test_results_section_present():
    text = get("/results")
    block = section(text, "visa")
    assert block, "VisA section missing"
    # After KolektorSDD2, before the next block.
    assert text.index('class="blk ksdd2"') < text.index('class="blk visa"')
    values = load_results()
    check_numbers(text, values)
    seen = visible(block)
    assert "Third dataset: VisA (smoke run)" in seen and LABEL in seen
    assert block.count("<tr data-cat=") == 12 and 'class="tot"' in block
    hard, easy = values["visa.hardest"]["value"], values["visa.easiest"]["value"]
    assert re.search(rf'<g data-cat="{hard}" data-mark="hard">', block)
    assert re.search(rf'<g data-cat="{easy}" data-mark="easy">', block)
    # The bars are sorted lowest first.
    order = re.findall(r'<g data-cat="([a-z0-9_]+)"', block)[:12]
    scores = [values[f"visa.cat.{c}.auroc"]["value"] for c in order]
    assert scores == sorted(scores)
    claims = seen.lower()
    for pattern in CLAIMS:
        assert not re.search(pattern, claims), pattern
    # The MVTec "Hardest of 15" chart keeps its own marks.
    hard15 = section(text, "hard")
    assert '<g data-cat="screw" data-mark="hard">' in hard15 and '<g data-cat="bottle" data-mark="easy">' in hard15


def test_results_path_and_footer_with_visa():
    text = get("/results")
    path = re.search(r'<ol class="path">.*?</ol>', text, re.S).group()
    assert "data-visa-path" in path
    assert re.findall(r"<em data-ui-ordinal>(\d)</em>", path) == ["1", "2", "3", "4"]
    assert "VisA (CC BY 4.0)" in text


def test_results_absent_hides_visa(monkeypatch):
    with_results(monkeypatch, {}, drop=("visa.", "acc2."))
    text = get("/results")
    assert section(text, "visa") is None and "VisA" not in visible(text)
    path = re.search(r'<ol class="path">.*?</ol>', text, re.S).group()
    assert re.findall(r"<em data-ui-ordinal>(\d)</em>", path) == ["1", "2", "3"]


def test_results_with_fixture_without_ci(monkeypatch):
    extra = collect(gen.visa, path=f"{FIX}/no_ci/results.csv")
    values = with_results(monkeypatch, extra, drop=("visa.",))
    text = get("/results")
    block = section(text, "visa")
    assert block.count("<tr data-cat=") == 2 and "—" in block
    check_numbers(text, values)


def test_model_card_sources_and_overview():
    values = load_results()
    model = get("/model")
    check_numbers(model, values)
    assert "data-visa" in model and LABEL in visible(model) and "VisA (CC BY 4.0)" in model
    sources = get("/sources")
    assert 'id="g-visa"' in sources and "VisA benchmark (smoke run)" in sources
    overview = visible(get("/"))
    assert "VisA (a single-seed smoke run, then one frozen Accuracy v2 run on its report split)" in overview and "Not on plant parts." in overview


def test_model_card_and_overview_absent(monkeypatch):
    with_results(monkeypatch, {}, drop=("visa.", "acc2."))
    assert "data-visa" not in get("/model")
    assert "VisA" not in visible(get("/"))
