"""T-B9: Hardest of 15 chart, Try-it part switcher, KolektorSDD2 block (present and absent)."""
import importlib.util
import re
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


def collect(fn, *args):
    values = {}

    def add(key, value, display, source, label="published", n="", commit=None, **extra):
        values[key] = dict(value=value, display=display, source=source, source_commit=commit or "0" * 40,
                           n=n, label=label, **extra)
    fn(add, *args)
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


# ---- generator keys -------------------------------------------------------

def test_category_keys_are_sourced():
    values = load_results()
    cats = {k: v for k, v in values.items() if k.startswith("mvtec.cat.")}
    assert len(cats) == values["mvtec.n_categories"]["value"] == 15
    for key, row in cats.items():
        assert row["source"] == "docs/sprint/S2_RESULTS/summary.json" and row["source_commit"], key
        assert row["display"] == f'{row["value"] * 100:.1f}%'
    assert min(cats, key=lambda k: cats[k]["value"]) == "mvtec.cat.screw.auroc_k8"
    assert cats["mvtec.cat.screw.auroc_k8"]["value"] == values["screw.auroc_k8"]["value"]
    assert values["mvtec.cat.bottle.auroc_k8"]["display"] == "99.8%"


def test_ksdd2_absent_is_running_without_numbers():
    values = load_results()
    if values["ksdd2.status"]["value"] == "done":
        pytest.skip("KolektorSDD2 results are merged")
    assert values["ksdd2.status"]["display"] == "Running"
    assert not [k for k in values if k.startswith("ksdd2.") and k != "ksdd2.status"]


def test_ksdd2_json_reader(monkeypatch):
    monkeypatch.setattr(gen, "KSDD2_JSON", "app/tests/fixtures/ksdd2/ksdd2_results.json")
    values = collect(gen.ksdd2, "0" * 40)
    assert values["ksdd2.status"]["value"] == "done"
    assert values["ksdd2.status"]["source"] == "app/tests/fixtures/ksdd2/ksdd2_results.json"
    for c in gen.KSDD2_CONDITIONS:
        for field in ("auroc", "auroc_ci_lo", "auroc_ci_hi", "recall", "recall_lb95", "false_alarm_rate", "fa_ub95"):
            assert f"ksdd2.{c}.{field}" in values
    assert values["ksdd2.k8.recall"]["display"] == "60.0%"
    assert values["ksdd2.full.auroc_ci_hi"]["display"] == "94.0%"
    assert "not our partner's parts" in values["ksdd2.k8.auroc"]["caveat"]


def test_ksdd2_csv_reader_takes_median_seed(monkeypatch):
    monkeypatch.setattr(gen, "KSDD2_JSON", "app/tests/fixtures/missing.json")
    monkeypatch.setattr(gen, "KSDD2_DIR", "app/tests/fixtures/ksdd2")
    values = collect(gen.ksdd2, "0" * 40)
    assert values["ksdd2.status"]["source"] == "app/tests/fixtures/ksdd2/per_seed.csv"
    assert values["ksdd2.k8.auroc"]["value"] == 0.80  # median of 0.79 / 0.80 / 0.82
    assert values["ksdd2.k8.recall"]["value"] == 0.58  # same seed as the AUROC
    assert values["ksdd2.k8.seeds"]["value"] == 3
    assert "ksdd2.k16.auroc" not in values and "ksdd2.full.auroc" in values


def test_ksdd2_csv_missing_columns_fails_loudly(tmp_path, monkeypatch):
    folder = ROOT / "app/tests/fixtures/ksdd2_bad"
    folder.mkdir(exist_ok=True)
    try:
        (folder / "r.csv").write_text("condition,auroc\nk=8,0.8\n")
        monkeypatch.setattr(gen, "KSDD2_JSON", "app/tests/fixtures/missing.json")
        monkeypatch.setattr(gen, "KSDD2_DIR", "app/tests/fixtures/ksdd2_bad")
        with pytest.raises(ValueError, match="add columns"):
            collect(gen.ksdd2, "0" * 40)
    finally:
        (folder / "r.csv").unlink()
        folder.rmdir()


# ---- results page ---------------------------------------------------------

def test_hardest_of_15_chart():
    text = TestClient(app).get("/results").text
    section = re.search(r'<section class="blk hard".*?</section>', text, re.S).group()
    assert ">15<" in section.split("</h2>")[0]
    for svg in re.findall(r'<svg class="hplot (?:lg|sm)".*?</svg>', section, re.S):
        cats = re.findall(r'<g data-cat="([a-z_]+)"', svg)
        assert len(cats) == 15 and cats[0] == "screw"
        values = [load_results()[f"mvtec.cat.{c}.auroc_k8"]["value"] for c in cats]
        assert values == sorted(values)
        screw = re.search(r'<g data-cat="screw" data-mark="hard">.*?</g>', svg).group()
        assert 'fill="#c2410c"' in screw and "hardest" in screw
        assert "easy contrast" in re.search(r'<g data-cat="bottle" data-mark="easy">.*?</g>', svg).group()
        assert 'role="img"' in svg and 'aria-labelledby="hard-h"' in svg
    rows = re.findall(r'<tr data-cat="([a-z_]+)">', section)
    assert len(rows) == 15 and rows[0] == "screw"
    assert "<details" in section and "Show as a table" in section


def test_ksdd2_absent_state_renders_running(monkeypatch):
    values = with_results(monkeypatch, {"ksdd2.status": dict(load_results()["ksdd2.status"], value="running",
                                                             display="Running")}, drop=("ksdd2.",))
    text = TestClient(app).get("/results").text
    block = re.search(r'<section class="blk ksdd2".*?</section>', text, re.S).group()
    assert 'data-ksdd2="running"' in block and "Running — results will appear here" in block
    assert "<table" not in block and not re.search(r"\d", re.sub(r"<[^>]+>", "", block).replace("KolektorSDD2", ""))
    path = re.search(r'<ol class="path">.*?</ol>', text, re.S).group()
    assert "Running" in re.findall(r"<li>.*?</li>", path, re.S)[0]
    check_numbers(text, values)


def test_ksdd2_queued_chip(monkeypatch):
    with_results(monkeypatch, {"ksdd2.status": dict(load_results()["ksdd2.status"], value="queued", display="Queued")},
                 drop=("ksdd2.",))
    text = TestClient(app).get("/results").text
    step = re.findall(r"<li>.*?</li>", re.search(r'<ol class="path">.*?</ol>', text, re.S).group(), re.S)[0]
    assert "Queued" in step and 'class="st wk"' in step


def test_ksdd2_present_state_renders_table(monkeypatch):
    monkeypatch.setattr(gen, "KSDD2_JSON", "app/tests/fixtures/ksdd2/ksdd2_results.json")
    values = with_results(monkeypatch, collect(gen.ksdd2, "0" * 40))
    text = TestClient(app).get("/results").text
    block = re.search(r'<section class="blk ksdd2".*?</section>', text, re.S).group()
    assert "results will appear here" not in block
    assert re.findall(r'<tr data-cond="([a-z0-9]+)">', block) == ["k8", "k16", "k64", "full"]
    assert "Real production images (KolektorSDD2), non-commercial licence; not our partner’s parts." in block
    for key in ("ksdd2.k8.auroc", "ksdd2.k8.auroc_ci_lo", "ksdd2.k8.recall_lb95", "ksdd2.full.fa_ub95"):
        assert f'data-src="{key}">{values[key]["display"]}<' in block
    step = re.findall(r"<li>.*?</li>", re.search(r'<ol class="path">.*?</ol>', text, re.S).group(), re.S)[0]
    assert ">Done<" in step and 'class="st dn"' in step
    assert "KolektorSDD2 (CC BY-NC-SA 4.0)" in text
    check_numbers(text, values)


# ---- try it: part switcher ------------------------------------------------

def isolate(monkeypatch, tmp_path):
    """These checks predate the KolektorSDD2 tab and the live run: keep the merged KSDD2 pack and the
    live-run keys out, so only the screw and (fixture) bottle packs are in play."""
    monkeypatch.setattr(demo_pack, "KSDD2_DIR", tmp_path / "no-ksdd2")


@pytest.fixture
def bottle(monkeypatch, tmp_path):
    isolate(monkeypatch, tmp_path)
    monkeypatch.setattr(demo_pack, "BOTTLE_DIR", FIXTURES / "mvtec_bottle")
    keys = collect(gen.demo_part, "app/tests/fixtures/mvtec_bottle", "bottle.", None)
    return with_results(monkeypatch, keys, drop=("live.",))


def test_bottle_tab_hidden_without_pack(tmp_path, monkeypatch):
    isolate(monkeypatch, tmp_path)
    monkeypatch.setattr(demo_pack, "BOTTLE_DIR", tmp_path / "missing")
    text = TestClient(app).get("/try?step=5").text
    assert 'class="parts"' not in text and "Bottle" not in text
    # Asking for the bottle without a pack falls back to the screw.
    assert 'id="vimg" src="/try/img/p1/heat"' in TestClient(app).get("/try?step=5&part=bottle").text


def test_bottle_tab_shows_with_pack(bottle):
    text = TestClient(app).get("/try?step=5").text
    nav = re.search(r'<nav class="parts".*?</nav>', text, re.S).group()
    assert re.findall(r'data-part="(\w+)"', nav) == ["screw", "bottle"]
    assert "Screw <span class=\"role\">(hardest)</span>" in nav and "(easy contrast)" in nav
    assert 'data-part="screw"' in nav and 'aria-current="page">Screw' in nav
    # The switch is secondary: only the inspector step shows it.
    assert 'class="parts"' not in TestClient(app).get("/try?step=3").text


def test_bottle_page_uses_bottle_keys(bottle):
    text = TestClient(app).get("/try?step=5&part=bottle").text
    assert 'aria-current="page">Bottle' in text
    for name in ("broken", "contamination", "good_0"):
        assert name not in text, name
    assert 'data-src="bottle.samples.missed"' not in text
    client = TestClient(app)
    order = [s["id"] for _, s in demo_pack.load_pack(part="bottle", axis=(0, 1)).pieces]
    piece = "p" + str(order.index("broken_large_000") + 1)
    # The fixture pack has no WebP copies, so the image route falls back to the original files.
    image = client.get(f"/try/img/{piece}/heat?part=bottle")
    assert image.status_code == 200
    assert image.content == (FIXTURES / "mvtec_bottle/broken_large_000_overlay.png").read_bytes()
    done = client.get("/try?step=5&part=bottle&piece=p1&d=" + "r" * len(order)).text
    assert 'data-src="bottle.samples.missed">1<' in done and 'data-src="bottle.samples.defects">3<' in done
    assert "the model catches" in done and "never hidden" in done
    check_numbers(done, bottle)
    assert "&amp;part=bottle" in text and "&amp;amp;" not in text
    assert "data-live-run" not in text
    check_numbers(text, bottle)


def test_screw_page_unchanged_with_bottle(bottle):
    text = TestClient(app).get("/try?step=5").text
    assert 'id="vimg" src="/try/img/p1/heat"' in text and "data-live-run" not in text
    assert 'data-src="samples.missed">' not in text and "part=bottle&" not in text
    check_numbers(text, bottle)
