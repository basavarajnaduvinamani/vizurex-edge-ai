"""T-B10: Try it as one guided five-step flow on /try."""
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

PACK = demo_pack.PACK_DIR
STEPS = range(1, 6)
CHIP = "Replay of a recorded run — no live model"


@pytest.fixture
def pack(tmp_path, monkeypatch):
    """A fixture copy of the demo pack (JSON + images, no refs/) that tests may change."""
    folder = tmp_path / "pack"
    folder.mkdir()
    for path in PACK.iterdir():
        if path.is_file() and path.suffix in (".json", ".jpg", ".png", ".webp"):
            shutil.copy(path, folder / path.name)
    monkeypatch.setattr(demo_pack, "PACK_DIR", folder)
    return folder


def get(path="/try", **headers):
    return TestClient(app).get(path, headers=headers)


def flow(text):
    return re.search(r'<div id="flow".*', text, re.S).group()


def visible(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text))


@pytest.mark.parametrize("step", STEPS)
def test_every_step_renders_with_chip_and_dots(pack, step):
    response = get(f"/try?step={step}")
    assert response.status_code == 200
    text = response.text
    assert f'data-step="{step}"' in text
    assert text.count("data-honesty") == 1 and CHIP in text
    dots = re.search(r'<ol class="dots".*?</ol>', text, re.S).group()
    assert re.findall(r'href="/try\?step=(\d)"', dots) == ["1", "2", "3", "4", "5"]
    assert dots.count('aria-current="step"') == 1
    assert re.search(rf'href="/try\?step={step}" aria-current="step"', dots)
    # Works without JS: every control is a plain link or a GET form to a server URL.
    assert 'hx-boost="true"' in text and 'hx-select="#flow"' in text


def test_bad_step_falls_back_to_step_one(pack):
    for bad in ("0", "9", "x", "-1"):
        assert 'data-step="1"' in get(f"/try?step={bad}").text


def test_htmx_request_gets_only_the_flow(pack):
    text = get("/try?step=3", **{"HX-Request": "true"}).text
    assert text.lstrip().startswith('<div id="flow"') and "<html" not in text and "<header" not in text
    assert CHIP in text


@pytest.mark.parametrize("step", STEPS)
def test_no_external_domains_in_links(pack, step):
    text = get(f"/try?step={step}").text
    for attr in re.findall(r'\s(?:href|src|action)="([^"]*)"', text):
        assert attr.startswith(("/", "#")) and not attr.startswith("//"), attr
    # T-B15: og:url and og:image in <meta> must be absolute (social previews); no link or text leaves the site.
    body = re.sub(r"<meta [^>]*>", "", text)
    assert "vercel.app" not in body and "://" not in re.sub(r'content=\'[^\']*\'', "", body)


@pytest.mark.parametrize("step", STEPS)
def test_old_links_and_live_button_are_gone(pack, step):
    text = get(f"/try?step={step}").text
    for gone in ("data-live-run", "Run live", ".onnx", "scorer.mjs", "/bench", "/register", "/reviewer/enter",
                 "/reviewer/lot-book", "Lot book", "/classic", "/sample-check"):
        assert gone not in text, gone
    assert [s.split("?v=")[0] for s in re.findall(r'<script[^>]*src="([^"]+)"', text)] == ["/static/reviewer/nav.mjs", "/static/htmx.min.js", "/static/reviewer/try.mjs"]
    assert not re.search(r"<style|style\s*=|<script(?![^>]*src)", text)


def test_nav_points_at_try_and_sample_check_redirects():
    nav = re.search(r'<nav class="main".*?</nav>', get("/results").text, re.S).group()
    assert 'href="/try">Try it<' in nav and "/sample-check" not in nav
    client = TestClient(app)
    response = client.get("/sample-check", follow_redirects=False)
    assert response.status_code in (302, 307) and response.headers["location"] == "/try"
    response = client.get("/sample-check?sample=scratch_head_000", follow_redirects=False)
    assert response.headers["location"] == "/try?step=5&piece=p5"
    for route in ("/", "/results", "/evidence"):
        assert 'href="/sample-check' not in client.get(route).text, route


def test_classic_page_still_reachable():
    response = get("/sample-check?engine=stub")
    assert response.status_code == 200
    assert str(response.url).endswith("/sample-check/classic?engine=stub")


def test_step1_register_form(pack):
    text = flow(get("/try?step=1").text)
    assert 'value="Countersunk screw (MVTec AD sample)"' in text
    assert "Simulated setup: nothing is saved" in text
    assert 'data-src="try.setup.views">4<' in text
    for key, check in routes.SCREW_CHECKS:
        assert f'<label data-check="{key}"><input type="checkbox" checked> {check}</label>' in text
    assert 'data-src="try.setup.checks">5<' in text
    form = re.search(r'<form class="regf" action="/try" method="get">.*?</form>', text, re.S).group()
    assert '<input type="hidden" name="step" value="2">' in form
    assert form.count(" name=") == 1 and form.count("<button") == 1 and ">Register " in form


def test_step2_refs_absent_shows_neutral_frames(pack):
    text = flow(get("/try?step=2").text)
    assert "the 16 good pieces the model compares against" in visible(text)
    assert "Reference images loading from pack" in text and 'data-refs="absent"' in text
    frames = re.search(r'<div class="refs empty".*?</div>', text, re.S).group()
    assert frames.count('<span class="frame">') == 16 and "<img" not in frames
    assert "train/good/005.png" in frames


def test_step2_refs_present_shows_real_images(pack):
    refs = pack / "refs"
    refs.mkdir()
    for i in range(16):
        (refs / f"ref_{i:02d}.webp").write_bytes(b"RIFF")
    (refs / "ref_00.jpg").write_bytes(b"jpg")  # WebP wins when both exist
    text = flow(get("/try?step=2").text)
    assert 'data-refs="present"' in text and "loading from pack" not in text
    srcs = re.findall(r'<img src="([^"]+)"', text)
    assert srcs == [f"/static/demo/mvtec_screw/refs/ref_{i:02d}.webp" for i in range(16)]
    assert "the 16 good pieces the model compares against" in visible(text)


def test_step3_four_real_defect_images(pack):
    text = flow(get("/try?step=3").text)
    srcs = re.findall(r'<img src="([^"]+)"', text)
    assert len(srcs) == 4 and not any("good_" in s for s in srcs)
    assert all(s.endswith("_768.webp") for s in srcs)
    # T-B14: one caveat strip for the step, not a tag on every image.
    assert text.count("ever to train") == 1 and text.count("data-caveat") == 1


def test_step4_trust_ladder_never_assisting(pack):
    text = flow(get("/try?step=4").text)
    assert re.findall(r'data-rung="(\w+)"', text) == ["Manual", "Collecting", "Shadowing", "Assisting"]
    assert re.search(r'class="rung now" data-rung="Shadowing"', text)
    assert 'class="rung now" data-rung="Assisting"' not in text
    status = re.search(r'<div class="status" data-status="(\w+)">(.*?)</div>', text, re.S)
    assert status.group(1) == "Shadowing" and "Assisting" not in status.group(2)
    assert "Shadowing — collecting evidence before it assists" in status.group(2)
    values = load_results()
    target = re.search(r'<span class="target">(.*?)</span></li>', text, re.S).group(1)
    assert 'data-src="evidence.assist_defective">29<' in target and 'data-src="evidence.assist_good">59<' in target
    row = re.search(r'<tr data-req="defects">(.*?)</tr>', text, re.S).group(1)
    assert f'data-src="samples.caught">{values["samples.caught"]["display"]}<' in row
    assert f'data-src="samples.defects">{values["samples.defects"]["display"]}<' in row and "Missed" in row
    assert "On track" in re.search(r'<tr data-req="good">(.*?)</tr>', text, re.S).group(1)
    assert "Not met" not in text


def test_trust_status_capped_at_shadowing():
    values = dict(load_results())
    for key, value in (("samples.caught", 29), ("samples.defects", 29), ("samples.false_alarms", 0),
                       ("samples.good", 59)):
        values[key] = dict(values[key], value=value)
    status = routes.trust_status(values)
    assert status["met"] and status["rung"] == "Shadowing" and "Assisting" not in status["label"]
    real = routes.trust_status(load_results())
    assert real["label"] == "Shadowing — collecting evidence before it assists"
    # Missed defects are an error; zero false alarms on too few good pieces is only "on track".
    assert real["defects_err"] and not real["good_err"] and not real["good_met"]


def test_step5_inspector_check(pack):
    text = flow(get("/try?step=5").text)
    assert len(re.findall(r'<a class="pick"', text)) == 6
    # Opaque ids: pieces p1..p6, images under /try/img/<piece>/<kind>; the first piece is p1 (thread side).
    assert re.findall(r'class="pick"[^>]*data-id="(\w+)"', text) == [f"p{i}" for i in range(1, 7)]
    assert 'id="vimg" src="/try/img/p1/heat"' in text and "/static/demo/" not in text
    assert re.findall(r'role="button" aria-pressed="(true|false)">(Accept|Retake|Reject)<', text) == [
        ("false", "Accept"), ("false", "Retake"), ("false", "Reject")]
    assert "Nothing is saved" in text
    # The miss count would tell how many pieces are defective: it waits for the end-of-check tally.
    assert 'data-src="samples.missed"' not in text and 'data-src="samples.defects"' not in text
    # Blind check: no ground-truth label or defect name until the inspector decides.
    assert re.findall(r'<b data-ui-ordinal>(Piece \d)</b>', text) == [f"Piece {i}" for i in range(1, 7)]
    assert "Defective · " not in text and "True catch" not in text and ">Miss<" not in text
    assert "Label hidden until you decide" in text and 'data-truth="hidden"' in text
    alt = re.search(r'id="vimg"[^>]*alt="([^"]*)"', text).group(1)
    assert "test/thread_side/000.png" not in text and "thread" not in alt.lower() and "label hidden" in alt


@pytest.mark.parametrize("choice,call", [("accept", "Your call would pass a defective screw."),
                                         ("reject", "Your call matches the label."),
                                         ("retake", "A retake photographs the piece again")])
def test_step5_reveals_label_and_outcome_after_a_decision(pack, choice, call):
    text = flow(get(f"/try?step=5&sample=scratch_head_000&choice={choice}").text)
    truth = re.search(r'<div class="truth" data-truth.*?<span class="call">.*?</span>', text, re.S).group()
    assert "Defective · scratch head" in truth and 'data-vx-call="miss"' in truth and call in truth
    you = {"accept": "wrong call", "reject": "right call", "retake": "retake, no call"}[choice]
    assert f'<span class="who">You:</span> {you}' in truth
    assert "Defective · <em>scratch head</em>" in text and "test/scratch_head/000.png" in text
    assert re.search(r'aria-current="true"><img[^>]*><span><b>Scratch head</b>', text)
    assert '<span class="who">VisureX:</span> miss' in truth


@pytest.mark.parametrize("sample,outcome", [("thread_top_000", "True catch"), ("scratch_head_000", "Miss"),
                                            ("good_000", "Correct pass")])
def test_step5_outcome_names(pack, sample, outcome):
    text = flow(get(f"/try?step=5&sample={sample}&reveal=1").text)
    assert f'<span class="who">VisureX:</span> {outcome.lower()}</span>' in text and "Shown from a link" in text
    assert '<span class="who">You:</span>' not in text
    hidden = flow(get(f"/try?step=5&sample={sample}").text)
    assert '<span class="who">VisureX:</span>' not in hidden


def test_step5_choice_and_image_view_without_js(pack):
    text = flow(get("/try?step=5&sample=scratch_head_000&view=img&choice=reject").text)
    assert "Looks normal" in text and "Near miss:" in text and 'data-vx-call="miss"' in text
    assert 'id="vimg" src="/try/img/p5/image"' in text
    assert 'aria-pressed="true">Reject<' in text and "You chose <b>Reject</b>" in text
    assert "nothing is saved" in text.lower()
    assert 'aria-pressed="false">Accept<' in get("/try?step=5&choice=bogus").text


def test_webp_fallback_to_original(pack):
    for path in pack.glob("*.webp"):
        path.unlink()
    response = get("/try/img/p2/heat")
    assert response.status_code == 200 and response.headers["content-type"] == "image/png"
    assert response.content == (pack / "thread_top_000_overlay.png").read_bytes()


def test_hash_mismatch_shows_no_result(pack):
    row = json.loads((pack / "thread_top_000.json").read_text())
    row["original_sha256"] = "0" * 64
    (pack / "thread_top_000.json").write_text(json.dumps(row))
    text = get("/try?step=5").text
    assert "Demo pack failed its hash check" in text and 'id="vimg"' not in text


def test_missing_pack_shows_pending(tmp_path, monkeypatch):
    monkeypatch.setattr(demo_pack, "PACK_DIR", tmp_path / "missing")
    for step in (3, 5):
        text = get(f"/try?step={step}").text
        assert "Demo pack pending" in text and "<img" not in flow(text)


@pytest.mark.parametrize("path", [f"/try?step={n}" for n in STEPS])
def test_every_number_has_a_source(pack, path):
    parser = VisibleNumbers(load_results())
    parser.feed(get(path).text)
    match = re.search(r".{0,45}\d.{0,45}", " ".join(parser.text))
    assert match is None, f"Unattributed number on {path}: {match.group()}"


def test_new_number_keys_are_sourced():
    values = load_results()
    for key in ("try.setup.views", "try.setup.checks", "samples.false_alarms"):
        assert values[key]["source"] and values[key]["source_commit"], key
    assert values["samples.false_alarms"]["source"] == "computed:demo_pack_counts"
    assert values["try.setup.views"]["value"] == 4
