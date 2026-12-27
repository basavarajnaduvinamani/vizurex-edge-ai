"""T-B16: integration of the merged industry assets (part A) and the new tools (part B)."""
import importlib.util
from html import escape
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


# ---- B2. lot-sampling tables (MIL-STD-105E Table I, Table II-A) -------------

from app.visurex_app.reviewer import sampling  # noqa: E402

KNOWN = [  # (code letter, AQL, n, Ac, Re): cells read straight from Table II-A
    ("L", "1.0", 200, 5, 6), ("K", "1.0", 125, 3, 4), ("J", "2.5", 80, 5, 6), ("G", "4.0", 32, 3, 4),
    ("H", "1.0", 50, 1, 2), ("M", "0.65", 315, 5, 6), ("N", "0.40", 500, 5, 6), ("E", "6.5", 13, 2, 3),
    ("F", "6.5", 20, 3, 4), ("A", "6.5", 2, 0, 1), ("B", "4.0", 3, 0, 1), ("C", "2.5", 5, 0, 1),
    ("D", "1.5", 8, 0, 1), ("L", "0.065", 200, 0, 1), ("R", "0.065", 2000, 3, 4), ("R", "0.65", 2000, 21, 22),
    ("Q", "1.0", 1250, 21, 22), ("K", "6.5", 125, 14, 15), ("J", "1.5", 80, 3, 4), ("H", "2.5", 50, 3, 4),
    ("G", "1.5", 32, 1, 2), ("P", "0.25", 800, 5, 6), ("D", "6.5", 8, 1, 2), ("M", "1.5", 315, 10, 11),
]
ARROWS = [  # (code letter, AQL, arrow, plan letter used, n, Ac, Re)
    ("B", "6.5", "up", "A", 2, 0, 1), ("K", "0.15", "up", "J", 80, 0, 1), ("K", "0.25", "down", "L", 200, 1, 2),
    ("A", "4.0", "down", "B", 3, 0, 1), ("A", "2.5", "down", "C", 5, 0, 1), ("N", "0.065", "down", "P", 800, 1, 2),
    ("M", "0.065", "up", "L", 200, 0, 1), ("M", "6.5", "up", "L", 200, 21, 22), ("R", "1.0", "up", "Q", 1250, 21, 22),
    ("C", "4.0", "up", "B", 3, 0, 1), ("C", "6.5", "down", "D", 8, 1, 2),
]


@pytest.mark.parametrize("letter,aql,n,ac,re_", KNOWN)
def test_table_ii_a_known_cells(letter, aql, n, ac, re_):
    assert sampling.TABLE_II_A[letter][1][aql] == (ac, re_)
    assert sampling.plan(letter, aql) == dict(letter=letter, n=n, ac=ac, re=re_, arrow="")


@pytest.mark.parametrize("letter,aql,arrow,used,n,ac,re_", ARROWS)
def test_table_ii_a_arrows_use_the_plan_they_point_to(letter, aql, arrow, used, n, ac, re_):
    assert sampling.TABLE_II_A[letter][1][aql] == arrow
    assert sampling.plan(letter, aql) == dict(letter=used, n=n, ac=ac, re=re_, arrow=arrow)


def test_table_i_level_ii_boundaries():
    for lot, letter in ((2, "A"), (8, "A"), (9, "B"), (15, "B"), (16, "C"), (50, "D"), (51, "E"), (150, "F"),
                        (280, "G"), (281, "H"), (500, "H"), (501, "J"), (1200, "J"), (1201, "K"), (3200, "K"),
                        (3201, "L"), (10000, "L"), (10001, "M"), (35000, "M"), (150000, "N"), (500000, "P"),
                        (500001, "Q"), (10 ** 7, "Q")):
        assert sampling.code_letter(lot) == letter, lot
    with pytest.raises(ValueError):
        sampling.code_letter(1)


def test_table_structure_and_left_out_column():
    assert sampling.AQLS == ["0.065", "0.10", "0.15", "0.25", "0.40", "0.65", "1.0", "1.5", "2.5", "4.0", "6.5"]
    assert [sampling.TABLE_II_A[k][0] for k in sampling.LETTERS] == [2, 3, 5, 8, 13, 20, 32, 50, 80, 125, 200, 315, 500, 800, 1250, 2000]
    with pytest.raises(ValueError):
        sampling.normal_aql("10")
    # Every arrow in every column resolves to a plan inside the table.
    for letter in sampling.LETTERS:
        for aql in sampling.AQLS:
            p = sampling.plan(letter, aql)
            assert p["re"] == p["ac"] + 1
    head = (ROOT / "app/visurex_app/reviewer/sampling.py").read_text(encoding="utf-8")[:1500]
    assert "MIL-STD-105E" in head and "public domain" in head and "AQL 10 column is left out" in head


def test_lot_plan_caps_n_at_the_lot():
    assert sampling.lot_plan(5000, "1.0") == dict(letter="L", n=200, ac=5, re=6, arrow="", code="L", lot=5000, full=False)
    small = sampling.lot_plan(5, "0.65")
    assert small["full"] and small["n"] == 5 and small["code"] == "A" and small["letter"] == "F"


# ---- B1/B2 binomial maths ---------------------------------------------------

def test_binomial_cdf_is_exact():
    for n, p, k in ((200, 0.01, 5), (29, 0.9, 28), (59, 0.05, 0), (13, 0.3, 4), (1250, 0.002, 21)):
        exact = sum(sampling.exact_pmf(x, n, p) for x in range(k + 1))
        assert sampling.binom_cdf(k, n, p) == pytest.approx(exact, rel=1e-10)
    assert sampling.binom_cdf(-1, 10, 0.5) == 0 and sampling.binom_cdf(10, 10, 0.5) == 1
    assert sampling.accept_probability(0, 200, 5) == 1


def test_trust_ladder_formulas():
    t = sampling.trust_ladder(0.01, 0.9, 0.05)
    assert t["pieces"] == pytest.approx(2900)
    assert t["pass_defects"] == pytest.approx(sampling.exact_pmf(29, 29, 0.9))
    assert t["pass_good"] == pytest.approx(sampling.exact_pmf(0, 59, 0.05))
    assert t["joint"] == pytest.approx(0.9 ** 29 * 0.95 ** 59)
    assert t["attempts"] == pytest.approx(1 / t["joint"])
    perfect = sampling.trust_ladder(0.02, 1, 0)
    assert perfect["joint"] == 1 and perfect["attempts"] == 1 and perfect["pieces"] == pytest.approx(1450)
    assert sampling.observed_rate(0, 0.8, 0.02) == 0.02 and sampling.observed_rate(1, 0.8, 0.02) == 0.8


# ---- B1 Evidence simulator ---------------------------------------------------

def test_evidence_simulator_defaults_and_query():
    values = load_results()
    text = get("/evidence")
    sim = re.search(r'<section class="blk sim".*?</section>', text, re.S).group()
    assert 'data-defects="29"' in sim and 'data-good="59"' in sim and 'id="f-ladder"' in sim
    r, f = values["ksdd2.full.recall_lb95"]["value"], values["ksdd2.full.fa_ub95"]["value"]
    t = sampling.trust_ladder(values["tools.example_p"]["value"], r, f)
    assert f'data-out="pieces" data-calc="f-ladder">{escape(sampling.count(t["pieces"]))}<' in sim
    assert f'data-out="joint" data-calc="f-ladder">{escape(sampling.pct(t["joint"]))}<' in sim
    # No JavaScript: the form is a GET the server answers.
    sim2 = get("/evidence?p=2&r=95&f=1")
    t2 = sampling.trust_ladder(0.02, 0.95, 0.01)
    assert f'>{escape(sampling.count(t2["pieces"]))}<' in sim2 and f'>{escape(sampling.pct(t2["joint"]))}<' in sim2
    assert 'method="get" action="/evidence#sim"' in sim and "<noscript>" in sim
    # Out-of-range input is clamped, never an error.
    assert TestClient(app).get("/evidence?p=abc&r=500&f=-3").status_code == 200
    assert 'href="/sampling"' in text and 'href="/model"' in text


# ---- B2 /sampling ------------------------------------------------------------

def test_sampling_page_default_plan_banner_and_curves():
    text = get("/sampling")
    assert "VisureX changes who looks at a sampled piece, never n or Ac." in text
    assert 'data-out="n" data-calc="t-source">200<' in text and 'data-out="ac" data-calc="t-source">5<' in text
    assert 'data-out="re" data-calc="t-source">6<' in text
    assert re.search(r'<path data-curve="perfect" d="M[\d.,LM]+"', text) and re.search(r'<path data-curve="seen" d="M', text)
    assert "<script type=\"application/json\" data-table>" in text
    data = json.loads(re.search(r'<script type="application/json" data-table>(.*?)</script>', text, re.S).group(1))
    assert data["rows"]["L"]["n"] == 200 and data["rows"]["L"]["cells"][6] == [5, 6]
    assert "ISO 2859-1" in text and "AQL 10" in text
    small = get("/sampling?lot=5&aql=0.65&bounds=screw")
    assert "inspect every piece" in small and 'data-out="full" hidden' not in small
    assert 'value="screw" data-r=' in small and re.search(r'value="screw"[^>]*checked', small)
    assert TestClient(app).get("/sampling?lot=x&aql=99").status_code == 200


def test_tools_in_nav_and_links():
    for route in ("/", "/results", "/evidence", "/sampling", "/model"):
        nav = re.search(r'<nav class="main".*?</nav>', get(route), re.S).group()
        assert '<a class="tools" href="/sampling"' in nav
    assert 'href="/model"' in get("/results") and 'href="/model"' in get("/sources")


# ---- B3 inspection record ------------------------------------------------------

def test_record_needs_every_piece_decided():
    assert TestClient(app).get("/try/record.csv?d=rr----").status_code == 404
    r = TestClient(app).get("/try/record?d=r", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].startswith("/try?step=5")


def test_record_csv_and_page():
    pack = demo_pack.load_pack()
    d = "rrartr"
    response = TestClient(app).get("/try/record.csv?d=" + d)
    assert response.status_code == 200 and response.headers["content-type"].startswith("text/csv")
    assert "attachment" in response.headers["content-disposition"]
    lines = response.content.decode("utf-8-sig").splitlines()
    assert lines[0] == '"Demo record, not a plant result"'
    assert lines[2] == "Piece,Inspector call,VisureX call,Agreement,Model sha8,Threshold,Recorded (UTC)"
    rows = [l.split(",") for l in lines[3:]]
    assert [r[0] for r in rows] == [f"p{i}" for i in range(1, 7)]
    for (piece, sample), row, code in zip(pack.pieces, rows, d):
        assert row[1] == {"r": "Reject", "a": "Accept", "t": "Retake"}[code]
        assert row[2] == ("Look here" if sample["flagged"] else "Looks normal")
        assert row[3] == ("No call (retake)" if code == "t" else "Agree" if (code == "r") == sample["flagged"] else "Disagree")
        assert row[4] == load_results()["model.pack_sha8"]["display"] and row[5] == f"{sample['threshold']:.4f}"
        assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", row[6])
    page = get("/try/record?d=" + d)
    assert "Demo record, not a plant result" in page and 'href="/try/record.csv?d=rrartr"' in page
    assert page.count("<tr data-piece=") == 6
    done = get("/try?step=5&piece=p1&d=" + d)
    assert 'href="/try/record?d=rrartr"' in done and 'href="/try/record.csv?d=rrartr"' in done
    assert "/try/record" not in get("/try?step=5&piece=p1&d=rr----")


def test_record_csv_reuses_the_guarded_writer():
    from app.visurex_app.exports import csv_table
    out = csv_table(("a",), [("=1+1",)]).decode("utf-8-sig").splitlines()
    assert out == ["a", "'=1+1"]


# ---- B4 model card ------------------------------------------------------------

def test_model_card_numbers_come_from_results():
    values = load_results()
    text = get("/model")
    for key in ("card.backbone", "card.input_px", "card.k", "card.threshold", "card.encoder_sha8", "card.export_commit",
                "explore.screw.recall_lb95", "explore.screw.fa_ub95", "ksdd2.full.recall_lb95", "ksdd2.full.fa_ub95",
                "prereg.recall_lb95", "prereg.fa_ub95", "fa.0_of_41_upper95", "ksdd2.full.auroc_ci_lo"):
        assert f'data-src="{key}">{values[key]["display"]}<' in text, key
    meta = json.loads((MODEL / "bank.json").read_text(encoding="utf-8"))
    assert values["card.encoder_sha8"]["value"] == meta["encoder"]["sha256"][:8]
    assert values["card.export_commit"]["value"] == meta["execution_commit"]
    limits = re.search(r'<div class="no" data-claims="not"><h2><i></i>Known limits</h2>.*?</ul>', text, re.S).group()
    assert "cannot prove a false-alarm rate" in limits
    assert 'data-claims="not"' in re.search(r'<section class="blk lat".*?>', text).group()
