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


# ---- B/C. threshold explorer, per-type recall, misses gallery -------------

BD = "app/tests/fixtures/breakdown"


@pytest.fixture
def breakdown(monkeypatch):
    box = {}

    def run(add):
        box["explorer"] = gen.breakdown(add, BD)
    keys = collect(run)
    values = with_results(monkeypatch, keys)
    monkeypatch.setattr(routes.reviewer_data, "load_explorer", lambda: box["explorer"])
    return values, box["explorer"]


def test_breakdown_absent_hides_explorer_and_table(monkeypatch):
    # Isolated from the merged breakdown data: no explorer.json and no explore./breakdown. keys.
    monkeypatch.setattr(routes.reviewer_data, "load_explorer", lambda: None)
    values = with_results(monkeypatch, {}, drop=("explore.", "breakdown."))
    text = get("/results")
    assert "data-explorer" not in text and "explorer.mjs" not in text and "data-breakdown" not in text
    assert TestClient(app).get("/results/explorer.json").status_code == 404
    # The misses gallery needs only the demo pack, so it stays.
    block = section(text, "miss")
    assert block and "Per-defect-type recall appears here once its source file is merged." in block
    assert re.findall(r'data-miss="(\w+)"', block) == ["scratch_head_000", "thread_side_000", "manipulated_front_000"]
    check_numbers(text, values)


def test_breakdown_reader_picks_try_it_model_and_full_pool(breakdown):
    values, explorer = breakdown
    assert explorer["screw"]["model"] == "ViT-S-14-448 k16" and explorer["screw"]["seed"] == "0"
    assert explorer["ksdd2"]["model"] == "full" and explorer["ksdd2"]["seed"] == "1"
    assert len(explorer["screw"]["scores"]) == 18 and len(explorer["ksdd2"]["scores"]) == 12
    tau = explorer["screw"]["threshold"]
    caught = sum(1 for s, y in explorer["screw"]["scores"] if y and s > tau)
    assert values["explore.screw.caught"]["value"] == caught
    assert values["breakdown.exp.thread_side.seeds"]["value"] == 3
    assert values["breakdown.base.thread_side.seeds"]["value"] == 1


def test_breakdown_present_shows_explorer_and_table(breakdown):
    values, explorer = breakdown
    text = get("/results")
    assert re.search(r'<script type="module" src="/static/reviewer/explorer.mjs\?v=\w+"></script>', text)
    block = section(text, "thx")
    assert re.findall(r'data-ds="(\w+)"', block) == ["screw", "ksdd2"]
    assert "post-hoc, for exploration" in block and "Calibrated threshold, set on train-good images" in block
    for key in ("explore.screw.threshold", "explore.screw.caught", "explore.ksdd2.false_alarms", "explore.ksdd2.fa_rate"):
        assert f'data-src="{key}">{values[key]["display"]}<' in block, key
    # Progressive enhancement: the slider and plot appear only once the module has the data.
    assert re.search(r'class="thx-ctl" hidden', block) and re.search(r'<svg class="thx-plot"[^>]*hidden', block)
    table = re.search(r"<table[^>]*data-breakdown.*?</table>", text, re.S).group()
    assert re.findall(r'data-type="(\w+)"', table) == ["manipulated_front", "scratch_head", "scratch_neck",
                                                      "thread_side", "thread_top"]
    assert 'data-src="breakdown.exp.thread_side.recall_lo"' in table and "Published baseline" in table
    response = TestClient(app).get("/results/explorer.json")
    assert response.status_code == 200 and response.json() == explorer
    check_numbers(text, values)


def test_breakdown_missing_threshold_fails_loudly(tmp_path, monkeypatch):
    folder = tmp_path / "bd"
    folder.mkdir()
    (folder / "screw_scores.csv").write_text("file,label,score\na.png,good,0.1\n", encoding="utf-8")
    monkeypatch.setattr(gen, "ROOT", tmp_path)
    with pytest.raises(ValueError, match="threshold"):
        gen.breakdown(lambda *a, **k: None, "bd")


# ---- D. KolektorSDD2 tab on Try it step 5 ---------------------------------

@pytest.fixture
def kpack(monkeypatch):
    monkeypatch.setattr(demo_pack, "KSDD2_DIR", FIXTURES / "ksdd2_pack")
    keys = collect(gen.demo_part, "app/tests/fixtures/ksdd2_pack", "kdemo.", None)
    return with_results(monkeypatch, keys)


def test_ksdd2_tab_hidden_without_pack(tmp_path, monkeypatch):
    monkeypatch.setattr(demo_pack, "KSDD2_DIR", tmp_path / "missing")
    text = get("/try?step=5")
    assert 'data-part="ksdd2"' not in text and "data-licence" not in text
    assert 'id="vimg" src="/try/img/p1/heat"' in get("/try?step=5&part=ksdd2")


def test_ksdd2_tab_shows_with_pack_and_licence(kpack):
    text = get("/try?step=5")
    nav = re.search(r'<nav class="parts[^"]*".*?</nav>', text, re.S).group()
    assert 'data-part="ksdd2"' in nav and "(real production)" in nav
    assert "data-licence" not in text  # licence line only on the KolektorSDD2 tab
    text = get("/try?step=5&part=ksdd2")
    assert re.search(r'data-part="ksdd2"[^>]*aria-current="page"', text)
    assert "KolektorSDD2 (CC BY-NC-SA 4.0): real production images" in text
    assert re.findall(r'class="pick"[^>]*data-id="(\w+)"', text) == ["p1", "p2", "p3", "p4"]
    assert not re.search(r"caught_|missed_|fa_0|pass_0", text)
    assert 'src="/try/img/p1/image?part=ksdd2"' in text
    assert ">Piece 1<" in text and "Look here" in text and ">Defect 1<" not in text
    revealed = get("/try?step=5&part=ksdd2&sample=caught_000&choice=reject")
    assert ">Defect 1<" in revealed and "Your call matches the label." in revealed
    assert 'data-src="kdemo.samples.missed"' not in text
    done = get("/try?step=5&part=ksdd2&piece=p1&d=rrar")
    assert 'data-src="kdemo.samples.missed">1<' in done and "data-tally" in done
    assert 'class="ph real tall"' in text and 'width="80" height="220"' in text
    assert "KolektorSDD2 (CC BY-NC-SA 4.0)</span>, non-commercial" in text
    check_numbers(text, kpack)
    text = get("/try?step=5&part=ksdd2&sample=fa_002&choice=accept")
    assert "VisureX:</span> false alarm" in text and "Looks normal" not in re.search(r'<div class="verdict.*?</div>', text, re.S).group()


def test_ksdd2_pack_ignores_non_sample_json(tmp_path, monkeypatch):
    folder = tmp_path / "ksdd2"
    shutil.copytree(FIXTURES / "ksdd2_pack", folder)
    (folder / "manifest.json").write_text('{"files": []}', encoding="utf-8")
    pack = demo_pack.load_pack(folder, part="ksdd2", axis=(0.2, 0.7))
    assert pack.state == "ok" and len(pack.samples) == 4


# ---- F. latency card -------------------------------------------------------

def test_latency_absent_hides_card(monkeypatch):
    with_results(monkeypatch, {}, drop=("latency.",))
    text = get("/results")
    assert section(text, "lat") is None and "data-latency" not in text


def test_latency_present_shows_gpu_then_cpu(monkeypatch):
    keys = collect(gen.latency, "app/tests/fixtures/latency/latency.csv")
    values = with_results(monkeypatch, keys, drop=("latency.",))
    assert values["latency.gpu_torch.p50_ms"]["display"] == "41.3"
    text = get("/results")
    block = section(text, "lat")
    assert "Development laptop, scoring only, not end-to-end capture" in block
    assert re.findall(r'data-lat="(\w+)"', block) == ["gpu_torch", "cpu_onnxruntime_cpu_ep", "cpu_torch"]
    for key in ("latency.gpu_torch.p50_ms", "latency.gpu_torch.p95_ms", "latency.cpu_torch.p95_ms"):
        assert f'data-src="{key}">{values[key]["display"]}<' in block
    assert 'data-src="latency.gpu_torch.runs">200<' in block
    check_numbers(text, values)


def test_latency_missing_columns_fail_loudly(tmp_path, monkeypatch):
    (tmp_path / "l.csv").write_text("device,mean_ms\ncpu,3\n", encoding="utf-8")
    monkeypatch.setattr(gen, "ROOT", tmp_path)
    with pytest.raises(ValueError, match="p50"):
        gen.latency(lambda *a, **k: None, "l.csv")


# ---- E. live run in the browser --------------------------------------------

LIVE_FIX = FIXTURES / "live_model"


@pytest.fixture
def live_pack(tmp_path, monkeypatch):
    folder = tmp_path / "mvtec_screw"
    shutil.copytree(demo_pack.PACK_DIR, folder, ignore=shutil.ignore_patterns("model"))
    shutil.copytree(LIVE_FIX, folder / "model")
    monkeypatch.setattr(demo_pack, "PACK_DIR", folder)
    return folder


def test_live_absent_keeps_replay_unchanged():
    if (demo_pack.PACK_DIR / "model" / "bank.json").is_file():
        pytest.skip("the real model pack is merged")
    text = get("/try?step=5")
    assert "data-live" not in text and "live.mjs" not in text
    assert [s.split("?v=")[0] for s in re.findall(r'<script[^>]*src="([^"]+)"', text)] == ["/static/reviewer/nav.mjs", "/static/htmx.min.js", "/static/reviewer/try.mjs"]
    assert "Replay of a recorded run — no live model" in text


def test_live_present_and_parity_passed_shows_the_runner(live_pack, monkeypatch):
    values = with_results(monkeypatch, collect(gen.live, "app/tests/fixtures/live_model"))
    assert values["live.parity_ok"]["value"] == "true" and values["live.parity_n"]["value"] == 6
    text = get("/try?step=5")
    assert [s.split("?v=")[0] for s in re.findall(r'<script[^>]*src="([^"]+)"', text)] == ["/static/reviewer/nav.mjs", "/static/htmx.min.js", "/static/reviewer/try.mjs", "/static/reviewer/live.mjs"]
    panel = re.search(r'<div class="live" data-live.*?Runs on WebGPU', text, re.S).group()
    assert '<meta name="vx-live-model" content="/static/demo/mvtec_screw/model/">' in text and " hidden>" in panel
    assert "Run the model in your browser" in panel
    assert re.search(r'About <data value="[^"]+" data-src="live.download_mb">\d+</data> MB download, use Wi-Fi\.', panel)
    assert "Out of distribution: this model only knows MVTec screws." in panel
    # The chip still says replay: only a finished browser run changes it (client side).
    assert "Replay of a recorded run — no live model" in text
    # Bottle has no live model: no panel there.
    check_numbers(text, values)
    # Every step carries the module so the panel binds after htmx swaps.
    assert "/static/reviewer/live.mjs" in get("/try?step=1")


@pytest.mark.parametrize("mutate", ["fail", "five", "missing"])
def test_live_hidden_when_parity_fails_or_files_missing(live_pack, monkeypatch, tmp_path, mutate):
    model = tmp_path / "fix"
    shutil.copytree(LIVE_FIX, model)
    parity = json.loads((model / "parity.json").read_text())
    if mutate == "fail":
        parity["rows"][2]["abs_diff"] = 0.0021
    elif mutate == "five":
        parity["rows"] = parity["rows"][:5]
    (model / "parity.json").write_text(json.dumps(parity))
    if mutate == "missing":
        (model / "bank.bin.part1").unlink()
        monkeypatch.setattr(gen, "ROOT", tmp_path)
        monkeypatch.setattr(gen, "source_commit", lambda path: "0" * 40)
        with pytest.raises(ValueError, match="missing"):
            gen.live(lambda *a, **k: None, "fix")
        return
    monkeypatch.setattr(gen, "ROOT", tmp_path)
    monkeypatch.setattr(gen, "source_commit", lambda path: "0" * 40)
    values = with_results(monkeypatch, collect(gen.live, "fix"))
    assert values["live.parity_ok"]["value"] == "false"
    text = get("/try?step=5")
    assert "data-live" not in text and "live.mjs" not in text


def test_parity_reader_accepts_common_layouts():
    assert gen.parity_diffs([{"sample": "a", "recorded": 0.2, "onnx": 0.2004}]) == pytest.approx([0.0004])
    assert gen.parity_diffs({"a": {"abs_diff": 0.0001}, "b": {"diff": -0.0002}}) == pytest.approx([0.0001, 0.0002])
    assert gen.parity_diffs({"samples": [{"python_score": 1, "ort_score": 1.5}], "max_abs_diff": 0.5}) == [0.5]
    with pytest.raises(ValueError):
        gen.parity_diffs([{"sample": "a"}])


def test_ort_is_self_hosted_and_listed():
    copy = (ROOT / "app/scripts/copy_ort.mjs").read_text(encoding="utf-8")
    for name in ("ort.webgpu.min.mjs", "ort-wasm-simd-threaded.jsep.wasm", "ort-wasm-simd-threaded.jsep.mjs"):
        assert name in copy
    live = (ROOT / "app/visurex_app/static/reviewer/live.mjs").read_text(encoding="utf-8")
    assert "'/static/ort/ort.webgpu.min.mjs'" in live and "://" not in live
    assert (ROOT / "app/visurex_app/static/reviewer/knn_min.onnx").is_file()


# ---- G. speed and staying on the domain -------------------------------------

PAGES = ["/", "/results", "/evidence"] + [f"/try?step={n}" for n in range(1, 6)]


@pytest.mark.parametrize("route", PAGES)
def test_only_citations_leave_the_domain(route):
    text = get(route)
    for tag in re.findall(r"<a\b[^>]*>", text):
        href = re.search(r'href="([^"]*)"', tag)
        if not href or href.group(1).startswith(("/", "#")):
            continue
        assert href.group(1).startswith("https://"), tag
        assert re.search(r'class="[^"]*\bsrc\b', tag), f"external link that is not a citation on {route}: {tag}"
    for attr in re.findall(r'<(?:img|script|link|source)\b[^>]*\s(?:src|href)="([^"]*)"', text):
        assert attr.startswith("/"), attr


def test_landing_and_results_prefetch_try():
    for route in ("/", "/results"):
        assert '<link rel="prefetch" href="/try">' in get(route)


@pytest.mark.parametrize("route", ["/", "/results"] + [f"/try?step={n}" for n in range(1, 6)])
def test_images_have_size_and_try_images_are_webp(route):
    text = get(route)
    for tag in re.findall(r"<img\b[^>]*>", text):
        assert re.search(r'\swidth="\d+"', tag) and re.search(r'\sheight="\d+"', tag), tag
        src = re.search(r'src="([^"]*)"', tag).group(1)
        if src.startswith("/static/demo/mvtec_screw/"):
            assert src.endswith(".webp"), src


def test_below_the_fold_images_are_lazy():
    text = get("/results")
    for tag in re.findall(r"<img\b[^>]*>", text):
        assert 'loading="lazy"' in tag, tag
    for step in (2, 3):
        for tag in re.findall(r"<img\b[^>]*>", get(f"/try?step={step}")):
            assert 'loading="lazy"' in tag, tag
