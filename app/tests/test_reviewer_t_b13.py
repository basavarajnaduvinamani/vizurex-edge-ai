"""T-B13 (panel round 2): blind inspector check with opaque piece ids, decisions that persist, one checks
vocabulary, run stamp link, quiet header on Try it steps 1-4, fixed Sources columns, favicon."""
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from app.main import app
from app.visurex_app.reviewer import demo_pack, load_results
from app.visurex_app.routes import reviewer as routes

FORBIDDEN = ("thread_top", "thread_side", "scratch_head", "scratch_neck", "manipulated_front", "broken",
             "contamination", "thread top", "thread side", "scratch head", "manipulated front", "good_00")
STATIC = ROOT / "app/visurex_app/static"


def client():
    return TestClient(app)


def flow(text):
    return re.search(r'<div id="flow".*', text, re.S).group()


def screw_order():
    return [s["id"] for _, s in demo_pack.load_pack().pieces]


def piece_of(sample_id):
    return "p" + str(screw_order().index(sample_id) + 1)


# 1 Blind order -------------------------------------------------------------------------------------------

def test_blind_order_is_fixed_mixed_and_not_step3_order():
    pack = demo_pack.load_pack()
    order = screw_order()
    assert order == screw_order()  # seeded: the same on every load
    assert sorted(order) == sorted(s["id"] for s in pack.samples)
    step3 = [s["id"] for s in pack.samples if not s["good"]]
    assert [i for i in order if not i.startswith("good")] != step3
    good = [i.startswith("good") for i in order]
    longest = max(len(m.group()) for m in re.finditer(r"T+|F+", "".join("TF"[g] for g in good)))
    assert longest <= 2 and good != sorted(good) and good != sorted(good, reverse=True)
    # The page shows the pieces in that order.
    text = flow(client().get("/try?step=5").text)
    assert re.findall(r'class="pick"[^>]*data-id="(\w+)"', text) == [f"p{i}" for i in range(1, 7)]


def test_step3_and_step5_image_order_differ():
    c = client()
    step3 = re.findall(r'<img src="/static/demo/mvtec_screw/(\w+?)(?:_768)?\.', flow(c.get("/try?step=3").text))
    first = screw_order()[0]
    assert step3[0] != first and step3 == [s["id"] for s in demo_pack.load_pack().samples if not s["good"]]


# 2 Opaque ids ---------------------------------------------------------------------------------------------

def test_step5_markup_names_no_defect_before_a_decision():
    c = client()
    for part, n in (("screw", 6), ("bottle", 5)):
        for i in range(1, n + 1):
            for view in ("heat", "img"):
                url = f"/try?step=5&piece=p{i}&view={view}" + (f"&part={part}" if part != "screw" else "")
                text = c.get(url).text
                if part != "screw" and 'data-part="bottle"' not in text:
                    pytest.skip("bottle pack not in this build")
                lower = text.lower()
                for word in FORBIDDEN:
                    assert word not in lower, (url, word)
                assert "/static/demo/mvtec_" not in flow(text), url


def test_image_route_serves_the_mapped_sample_under_opaque_name():
    c = client()
    pack = demo_pack.load_pack()
    for piece, sample in pack.pieces:
        for kind, field in routes.IMAGE_KINDS.items():
            response = c.get(f"/try/img/{piece}/{kind}")
            assert response.status_code == 200, (piece, kind)
            prefix = "/static/demo/mvtec_screw/"
            assert sample[field].startswith(prefix)
            name = sample[field].removeprefix(prefix)
            assert response.content == (demo_pack.PACK_DIR / name).read_bytes()
            assert "max-age" in response.headers["cache-control"]
            assert not any(w in str(response.headers).lower() for w in FORBIDDEN)
    assert c.get("/try/img/p9/heat").status_code == 404
    assert c.get("/try/img/p1/secret").status_code == 404
    assert c.get("/try/img/p1/heat?part=nope").status_code == 404


def test_old_sample_links_redirect_to_piece_ids():
    c = client()
    piece = piece_of("scratch_head_000")
    response = c.get("/try?step=5&sample=scratch_head_000&reveal=1", follow_redirects=False)
    assert response.status_code == 307
    query = parse_qs(urlsplit(response.headers["location"]).query)
    assert query == {"step": ["5"], "reveal": ["1"], "piece": [piece]}
    response = c.get("/sample-check?sample=scratch_head_000", follow_redirects=False)
    assert response.headers["location"] == f"/try?step=5&piece={piece}"
    # Followed, the old link still shows that sample, revealed.
    text = flow(c.get("/try?step=5&sample=scratch_head_000&reveal=1").text)
    assert "Defective · scratch head" in text and f'data-sel="{piece}"' in text
    # Site pages link with piece ids now.
    for route in ("/", "/results", "/evidence"):
        assert "sample=" not in c.get(route).text, route


# 3 Counts wait for the end of the check -------------------------------------------------------------------

def test_defect_counts_hidden_until_check_complete():
    c = client()
    text = flow(c.get("/try?step=5").text)
    assert "Misses stay in" not in text and 'data-src="samples.missed"' not in text
    assert 'data-src="samples.defects"' not in text
    one = flow(c.get("/try?step=5&piece=p1&d=r-----").text)
    assert "Misses stay in" not in one and "data-tally" not in one


# 4 Reveal box: two labels ---------------------------------------------------------------------------------

@pytest.mark.parametrize("sample,choice,vx,you", [
    ("thread_top_000", "r", "true catch", "right call"), ("thread_top_000", "a", "true catch", "wrong call"),
    ("scratch_head_000", "r", "miss", "right call"), ("good_000", "a", "correct pass", "right call"),
    ("good_000", "r", "correct pass", "wrong call"), ("good_000", "t", "correct pass", "retake, no call")])
def test_reveal_box_has_separate_visurex_and_you_labels(sample, choice, vx, you):
    piece = piece_of(sample)
    d = ["-"] * 6
    d[int(piece[1:]) - 1] = choice
    text = flow(client().get(f"/try?step=5&piece={piece}&d={''.join(d)}").text)
    truth = re.search(r'<div class="truth" data-truth.*?<span class="call">', text, re.S).group()
    assert f'<span class="who">VisureX:</span> {vx}</span>' in truth
    assert f'<span class="who">You:</span> {you}</span>' in truth


# 5 Step 4 header ------------------------------------------------------------------------------------------

def test_step4_table_has_status_header():
    text = flow(client().get("/try?step=4").text)
    head = re.search(r'<table class="reqs"><thead>(.*?)</thead>', text, re.S).group(1)
    assert re.findall(r"<th[^>]*>([^<]*)</th>", head) == ["Requirement to assist", "Target", "This replay", "Status"]


# 6 Decisions persist and the tally ------------------------------------------------------------------------

def test_decisions_persist_across_pieces_without_js():
    c = client()
    text = flow(c.get("/try?step=5&piece=p1").text)
    reject = re.search(r'href="([^"]+)"[^>]*role="button" aria-pressed="false">Reject<', text).group(1)
    assert reject.replace("&amp;", "&") == "/try?step=5&piece=p1&d=r-----"
    text = flow(c.get("/try?step=5&piece=p1&d=r-----").text)
    # Every piece link and the next-piece button carry the decisions so far.
    picks = re.findall(r'<a class="pick[^"]*" role="radio" aria-checked="(?:true|false)" href="([^"]+)"', text)
    assert [p.replace("&amp;", "&") for p in picks] == [f"/try?step=5&piece=p{i}&d=r-----" for i in range(1, 7)]
    assert re.search(r'class="btn pri nextp" href="/try\?step=5&amp;piece=p2&amp;d=r-----"', text)
    assert 'data-decided="1"' in text
    # On the next piece, the first decision is still shown (named, with the call) and this one is hidden.
    text = flow(c.get("/try?step=5&piece=p2&d=r-----").text)
    assert 'class="pick done right"' in text or 'class="pick done wrong"' in text
    assert 'data-truth="hidden"' in text
    # The view switch keeps them too.
    assert "view=img&amp;d=r-----" in text
    # A malformed state starts over instead of failing.
    assert 'data-decided="0"' in flow(c.get("/try?step=5&piece=p2&d=zz").text)


def test_tally_after_all_six_decisions():
    pack = demo_pack.load_pack()
    pieces = pack.pieces
    vx = sum(s["flagged"] != s["good"] for _, s in pieces)
    c = client()
    all_right = "".join("a" if s["good"] else "r" for _, s in pieces)
    text = flow(c.get(f"/try?step=5&piece=p6&d={all_right}").text)
    tally = re.search(r'<div class="tally".*?</div>', text, re.S).group()
    assert f"You: 6/6 correct" in tally and f"VisureX: {vx}/6" in tally
    assert vx == load_results()["samples.caught"]["value"] + load_results()["samples.good"]["value"] - \
        load_results()["samples.false_alarms"]["value"]
    assert 'data-src="samples.missed">3<' in tally and "Misses stay in" in tally
    assert "Start the check again" in tally
    wrong = "".join("r" if s["good"] else "a" for _, s in pieces)
    assert "You: 0/6 correct" in flow(c.get(f"/try?step=5&d={wrong}").text)
    retakes = flow(c.get("/try?step=5&d=tttttt").text)
    assert "You: 0/6 correct" in retakes and "a retake is not a call" in retakes
    assert "data-tally" not in flow(c.get(f"/try?step=5&d={all_right[:5]}-").text)


# 7 One checks vocabulary ----------------------------------------------------------------------------------

def test_one_checks_vocabulary():
    names = [name for _, name in routes.SCREW_CHECKS]
    assert names == ["Thread side", "Thread top", "Scratch head", "Scratch neck", "Manipulated front"]
    assert load_results()["try.setup.checks"]["value"] == len(routes.SCREW_CHECKS)
    c = client()
    step1 = re.findall(r'<label data-check="(\w+)"><input type="checkbox" checked> ([^<]+)</label>',
                       c.get("/try?step=1").text)
    evidence = re.findall(r'<tr data-check="real" data-key="(\w+)"><td>([^<]+)</td>', c.get("/evidence").text)
    assert step1 == evidence == list(routes.SCREW_CHECKS)
    for old in ("Shank", "Dent", "Rust", "Burr"):
        assert f"> {old}<" not in c.get("/try?step=1").text and f"<td>{old}</td>" not in c.get("/evidence").text


# 8 Hero run stamp -----------------------------------------------------------------------------------------

def test_hero_run_stamp_links_to_its_source_row():
    c = client()
    stamp = re.search(r'<span class="mstamp".*?</span>', c.get("/").text, re.S).group()
    assert re.search(r'<a class="run" href="/sources#k-model.encoder_sha8"[^>]*>run <data value="11058928" '
                     r'data-src="model.encoder_sha8">11058928</data></a>', stamp)
    assert 'id="k-model.encoder_sha8"' in c.get("/sources").text


# 9 Try-it header ------------------------------------------------------------------------------------------

def test_try_header_next_is_hidden_until_step5():
    text = client().get("/try?step=2").text
    header = re.search(r'<header class="top">.*?</header>', text, re.S).group()
    assert re.search(r'<a class="btn sm nx" href="/evidence">Next: Evidence</a>', header)
    assert "btn pri" not in header
    css = (STATIC / "reviewer.css").read_text()
    assert ".rv.pg-tryit .hr .nx{display:none}" in css
    assert '.rv.pg-tryit:has(#flow[data-step="5"]) .hr .nx{display:inline-flex}' in css


# 10 Sources table layout ----------------------------------------------------------------------------------

def test_sources_tables_have_fixed_columns():
    text = client().get("/sources").text
    tables = re.findall(r'<table class="t srct">(.*?)</thead>', text, re.S)
    assert tables and all('<colgroup><col class="ck"><col class="cv"><col class="cs"><col class="cd"></colgroup>'
                          in t for t in tables)
    css = (STATIC / "reviewer.css").read_text()
    assert ".rv.pg-sources .srct{table-layout:fixed}" in css
    widths = [float(w) for w in re.findall(r"\.rv\.pg-sources \.srct col\.c[kvsd]\{width:([\d.]+)%\}", css)]
    assert len(widths) == 4 and sum(widths) == 100


# 11 Favicon -----------------------------------------------------------------------------------------------

def test_favicon_served_and_linked():
    c = client()
    for path in ("/favicon.ico", "/favicon.svg", "/static/favicon.svg"):
        response = c.get(path)
        assert response.status_code == 200, path
        assert response.headers["content-type"].startswith("image/svg+xml"), path
        assert response.text.startswith("<svg") and "#c2410c" in response.text
    for route in ("/", "/results", "/try", "/evidence", "/sources"):
        assert re.search(r'<link rel="icon" href="/static/favicon.svg\?v=\w+" type="image/svg\+xml">', c.get(route).text), route
