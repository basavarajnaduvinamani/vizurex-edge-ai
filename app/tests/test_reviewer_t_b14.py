"""T-B14: the hosted reviewer build has no exit to the old look; branded error pages; live-run card wording;
test-set browser (present and absent)."""
import re

import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.main import app, old_route

OLD = ["/bench", "/bench/L-115", "/register", "/register.xlsx", "/parts", "/part/W-12", "/ncr", "/ncr/1", "/station",
       "/station/replacement", "/settle", "/handover", "/audit", "/import", "/lot/L-110", "/today", "/about",
       "/welcome", "/signin", "/signin/inspector", "/classic", "/classic/index.html", "/sample-check/classic",
       "/quick-inspection", "/quick-inspection/start", "/plant", "/plant/x", "/reviewer/enter", "/reviewer/lot-book",
       "/record/N-1", "/decision/L-1", "/sort/L-1", "/reports", "/signout", "/action/decide/L-1"]
TO_TRY = {"/bench", "/bench/L-115", "/register", "/register.xlsx", "/parts", "/part/W-12"}
REVIEWER = ["/", "/results", "/try", "/try?step=5", "/evidence", "/sources", "/healthz", "/favicon.ico",
            "/static/reviewer.css", "/sample-check", "/try/img/p1/image"]


@pytest.fixture
def hosted(monkeypatch, tmp_path):
    monkeypatch.setenv("VISUREX_DB", str(tmp_path / "hosted.sqlite"))
    monkeypatch.setattr(main, "HOSTED", True)
    return TestClient(app)


@pytest.mark.parametrize("path", OLD)
def test_hosted_old_routes_redirect(hosted, path):
    for method in ("get", "post"):
        response = getattr(hosted, method)(path, follow_redirects=False)
        assert response.status_code == 302, (method, path)
        assert response.headers["location"] == ("/try?step=1" if path in TO_TRY else "/"), path


@pytest.mark.parametrize("path", REVIEWER)
def test_hosted_reviewer_routes_stay_open(hosted, path):
    assert old_route(path.split("?")[0]) is None
    response = hosted.get(path, follow_redirects=False)
    assert response.status_code in (200, 307), path


def test_hosted_404_and_403_are_branded_pages(hosted):
    response = hosted.get("/no-such-page")
    assert response.status_code == 404
    assert response.headers["content-type"].startswith("text/html")
    assert "reviewer.css" in response.text and "Page not found" in response.text
    assert '<nav class="main"' in response.text and 'href="/try?step=1"' in response.text
    for gone in ("/classic", "/bench", "{\"detail\""):
        assert gone not in response.text
    page = main.error_page(403)
    assert page.status_code == 403 and "This page is closed" in page.body.decode() and "reviewer.css" in page.body.decode()


def test_local_demo_unchanged(tmp_path, monkeypatch):
    monkeypatch.setenv("VISUREX_DB", str(tmp_path / "local.sqlite"))
    client = TestClient(app)
    assert client.post("/reviewer/enter", follow_redirects=False).headers["location"] == "/bench"
    assert client.get("/bench").status_code == 200
    # API clients still get JSON errors locally; a browser gets the branded page.
    assert client.get("/no-such-page").json() == {"detail": "Not Found"}
    html = client.get("/no-such-page", headers={"accept": "text/html"})
    assert html.status_code == 404 and "reviewer.css" in html.text


def test_no_exit_links_on_reviewer_pages(tmp_path, monkeypatch):
    monkeypatch.setenv("VISUREX_DB", str(tmp_path / "links.sqlite"))
    client = TestClient(app)
    for route in ["/", "/results", "/try?step=1", "/try?step=5", "/evidence", "/sources"]:
        text = client.get(route).text
        links = re.findall(r'(?:href|action)="([^"]+)"', text)
        assert not [l for l in links if old_route(l.split("?")[0].split("#")[0]) and l.startswith("/")], route
        assert "Single-photo demo" not in text and "Enter as reviewer" not in text


# ---- 2. live-run card: parity line names the six recorded images; comparison only against parity scores ----
from test_reviewer_t_b11 import LIVE_FIX, check_numbers, collect, gen, live_pack, with_results  # noqa: E402,F401


def test_live_card_parity_line_and_recorded_reference(live_pack, monkeypatch):
    values = with_results(monkeypatch, collect(gen.live, "app/tests/fixtures/live_model"))
    import json as _json
    parity = {r["sample"]: r["recorded"] for r in _json.loads((LIVE_FIX / "parity.json").read_text())["rows"]}
    client = TestClient(app)
    from app.visurex_app.reviewer import demo_pack
    pack = demo_pack.load_pack()
    for piece, sample in pack.pieces:
        text = client.get(f"/try?step=5&piece={piece}").text
        panel = re.search(r'<div class="live" data-live[^>]*>', text).group()
        # The live result is held to the score the exported model recorded for this image (parity.json),
        # not to another model's number.
        assert f'data-recorded="{parity[sample["id"]]}"' in panel, piece
        line = re.search(r'<p class="note" data-parity>(.*?)</p>', text, re.S).group(1)
        assert re.match(r'Parity on the <data value="6" data-src="live.parity_n">6</data> recorded images: largest difference '
                        r'<data value="[^"]+" data-src="live.parity_max_diff">0\.000000</data>', line)
        assert "the replay stays" in line
        check_numbers(text, values)
    # Drop zone in place of the raw file input, with a type and size hint.
    assert 'class="drop" data-live-drop' in text and 'type="file"' in text and "JPG, PNG or WebP" in text


def test_live_card_has_no_recorded_reference_without_a_parity_row(live_pack, monkeypatch):
    with_results(monkeypatch, collect(gen.live, "app/tests/fixtures/live_model"))
    rows = {"rows": [{"sample": "good_000", "recorded": 0.1, "onnx": 0.1, "abs_diff": 0.0}]}
    import json as _json
    (live_pack / "model" / "parity.json").write_text(_json.dumps(rows))
    from app.visurex_app.reviewer import demo_pack
    other = next(p for p, s in demo_pack.load_pack().pieces if s["id"] != "good_000")
    panel = re.search(r'<div class="live" data-live[^>]*>', TestClient(app).get(f"/try?step=5&piece={other}").text).group()
    assert "data-recorded" not in panel


# ---- 7. test-set browser: hidden until testset.json is present ----
import json as _json
import shutil as _shutil

from app.visurex_app.reviewer import demo_pack as _dp
from app.visurex_app.reviewer import testset as _ts
from test_reviewer_t_b11 import FIXTURES, kpack  # noqa: E402,F401

TS_SCREW = FIXTURES / "testset_screw"
TS_KSDD2 = FIXTURES / "testset_ksdd2"
TYPES = ("thread_top", "thread_side", "scratch_head", "scratch_neck", "manipulated_front", "thread top", "scratch head")


def test_testset_absent_hides_the_browser(tmp_path, monkeypatch):
    monkeypatch.setenv("VISUREX_DB", str(tmp_path / "ts.sqlite"))
    if (_dp.PACK_DIR / "testset" / "testset.json").is_file():
        pytest.skip("the real test set is merged")
    client = TestClient(app)
    text = client.get("/try?step=5").text
    assert "Pick any test image" not in text and 'class="sets"' not in text
    # A stale link falls back to the blind check.
    text = client.get("/try?step=5&set=test&t=t001").text
    assert 'class="tgrid"' not in text and 'class="picks' in text
    assert client.get("/try/test/screw/t001/image").status_code == 404


@pytest.fixture
def screw_testset(tmp_path, monkeypatch):
    folder = tmp_path / "mvtec_screw"
    _shutil.copytree(_dp.PACK_DIR, folder, ignore=_shutil.ignore_patterns("model", "testset"))
    _shutil.copytree(TS_SCREW, folder / "testset")
    monkeypatch.setattr(_dp, "PACK_DIR", folder)
    values = with_results(monkeypatch, collect(gen.testset, "screw", "app/tests/fixtures/testset_screw/testset.json"))
    return values


def grid(text):
    return re.search(r'<div class="tgrid".*?</div>', text, re.S).group()


def test_testset_present_grid_is_blind_and_paged(screw_testset):
    values = screw_testset
    assert values["testset.screw.n"]["value"] == 30 and values["testset.screw.good"]["value"] == 10
    client = TestClient(app)
    assert "Pick any test image" in client.get("/try?step=5").text
    text = client.get("/try?step=5&set=test").text
    cells = re.findall(r'data-tid="(t\d{3})"', grid(text))
    assert len(cells) == 24 and len(set(cells)) == 24
    assert cells != sorted(cells), "grid order is shuffled, not the export order"
    page2 = re.findall(r'data-tid="(t\d{3})"', grid(client.get("/try?step=5&set=test&pg=2").text))
    assert len(page2) == 6 and not set(page2) & set(cells)
    # Blind before a decision: no label, no defect type, no file name anywhere in the step markup.
    flow = re.search(r'<div id="flow".*', text, re.S).group()
    assert 'data-truth="hidden"' in flow and "data-truth aria-live" not in flow
    for word in TYPES + ("img/", ".jpg", "Defective ·", "no defect</em>"):
        assert word not in flow, word
    assert set(re.findall(r'src="(/try/test/[^"]+)"', flow)) <= {f"/try/test/screw/{t}/{k}" for t in cells for k in ("image", "heat", "thumb")}
    # Scores carry their recorded value and a source link to the test-set row.
    data = _json.loads((TS_SCREW / "testset.json").read_text())
    first = next(i for i in data["items"] if i["id"] == cells[0])
    assert f'<data value="{first["score"]}" data-tsrc="testset.screw.n">{first["score"]:.4f}</data>' in flow
    assert 'href="/sources#k-testset.screw.n"' in flow
    check_numbers(text.replace(f'{first["score"]:.4f}', "").replace("0.2157", ""), values)


def test_testset_decision_reveal_and_running_tally(screw_testset):
    client = TestClient(app)
    data = {i["id"]: i for i in _json.loads((TS_SCREW / "testset.json").read_text())["items"]}
    # t006: good, recorded score 0.23 over the threshold (a false alarm); t003 good; t001 defective.
    text = client.get("/try?step=5&set=test&t=t006&td=001r003a006r").text
    assert "data-truth aria-live" in text and "<b>Good</b>" in text
    assert 'data-vx-call="fa"' in text and 'data-you-call="wrong"' in text
    tally = re.search(r'<div class="tally ttally".*?</div>', text, re.S).group()
    assert "3 of 30" in tally and 'data-you="2"' in tally
    vx = sum((data[t]["score"] > 0.2157) != (data[t]["label"] == "good") for t in ("t001", "t003", "t006"))
    assert f'data-vx="{vx}"' in tally
    # A decision link adds to td and keeps the others.
    link = re.search(r'href="([^"]+)"[^>]*role="button" aria-pressed="false">Accept', text).group(1)
    assert "td=001r003a006a" in link.replace("&amp;", "&")
    defect = client.get("/try?step=5&set=test&t=t001&td=001r").text
    assert "Defective · " in defect and 'data-you-call="right"' in defect
    assert client.get("/try/test/screw/t001/heat").status_code == 200
    assert client.get("/try/test/screw/t999/heat").status_code == 404


def test_testset_ksdd2_present(tmp_path, monkeypatch, kpack):
    folder = tmp_path / "ksdd2"
    _shutil.copytree(FIXTURES / "ksdd2_pack", folder)
    _shutil.copytree(TS_KSDD2, folder / "testset")
    monkeypatch.setattr(_dp, "KSDD2_DIR", folder)
    kpack.update(collect(gen.testset, "ksdd2", "app/tests/fixtures/testset_ksdd2/testset.json"))
    client = TestClient(app)
    text = client.get("/try?step=5&part=ksdd2&set=test").text
    assert len(re.findall(r'data-tid="t\d{3}"', grid(text))) == 10
    assert "data-live" not in text  # live run is screw only
    revealed = client.get("/try?step=5&part=ksdd2&set=test&t=t001&td=001r").text
    assert "<b>Defective</b>" in revealed


def test_testset_reader_rejects_named_ids(tmp_path):
    (tmp_path / "a.jpg").write_bytes(b"x")
    with pytest.raises(ValueError, match="opaque"):
        _ts.parse({"items": [{"id": "thread_top_000", "label": "defective", "score": 0.3, "threshold": 0.2,
                              "image": "a.jpg"}]}, "screw", tmp_path)
    with pytest.raises(ValueError, match="missing"):
        _ts.parse([{"id": "t001", "label": "good", "score": 0.1, "threshold": 0.2, "image": "b.jpg"}], "screw", tmp_path)
    items, threshold = _ts.parse([{"id": "t002", "good": True, "recorded_score": 0.25, "threshold": 0.2, "file": "a.jpg"},
                                  {"id": "t001", "label": "defective", "defect_type": "scratch_head", "score": 0.1,
                                   "threshold": 0.2, "image": "a.jpg"}], "screw", tmp_path)
    assert [i["id"] for i in items] == ["t001", "t002"] and items[1]["result_class"] == "fa" and items[0]["result"] == "Miss"
