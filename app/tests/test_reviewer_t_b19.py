"""T-B19: round-4 reviewer panel fixes (takeaway line, latency summary, one shared footer, spaces around
inline tags, sticky contents, one percentage format, legend, lazy images in print, empty-heatmap strip,
live-run state switching, best result on the Overview)."""
import re
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from app.main import app
from app.visurex_app.reviewer import load_results, sampling
from app.visurex_app.reviewer.demo_pack import load_pack
from app.visurex_app.routes import reviewer as rv

PKG = ROOT / "app/visurex_app"
PAGES = ["/", "/results", "/try?step=1", "/try?step=5", "/evidence", "/sampling", "/model", "/sources"]


def get(path):
    response = TestClient(app).get(path)
    assert response.status_code == 200, path
    return response.text


def footer(text):
    return re.search(r"<footer.*?</footer>", text, re.S).group()


def test_takeaway_says_the_bar_is_strict_on_purpose():
    line = rv.ladder_takeaway(0.001, 0.5, 0.5, [])
    assert line == "At these rates, a check would not reach Assisting yet; it first needs a higher catch rate or fewer false alarms. The bar is strict on purpose."
    assert "The bar is strict on purpose." in (PKG / "static/reviewer/tools.mjs").read_text(encoding="utf-8")


def test_latency_summary_names_the_fastest_device_from_keys():
    values = load_results()
    rows = rv.latency_rows(values)
    fast = min(rows, key=lambda r: values[f"latency.{r}.p50_ms"]["value"])
    text = get("/results")
    line = re.search(r'<span class="fs-n num" data-lat-summary>(.*?)</span></summary>', text, re.S).group(1)
    assert f'data-src="latency.{fast}.p50_ms">{values[f"latency.{fast}.p50_ms"]["display"]}<' in line
    plain = re.sub(r"<[^>]+>", "", line)
    assert plain == f'p50 {values[f"latency.{fast}.p50_ms"]["display"]} ms on a GTX 1650 development laptop, scoring only'


def test_one_shared_footer_on_every_reviewer_page():
    shared = None
    for page in PAGES:
        foot = footer(get(page))
        line = re.search(r'<span data-bench-footer>.*?all sources</a>\.', foot, re.S).group()
        assert shared in (None, line), page
        shared = line
        assert "MVTec AD (CC BY-NC-SA 4.0)" in foot and "non-commercial benchmark use" in foot
        for key in ("mvtec.macro_auroc_k8", "ksdd2.status", "visa.macro_auroc_k16"):
            assert f'href="/sources#k-{key}" title="Source of {key}"' in foot
    error = TestClient(app).get("/no-such-page", headers={"accept": "text/html"}).text
    assert shared in footer(error)
    # Page notes stay short and never repeat the licence line.
    for page in ("/evidence", "/sampling", "/model", "/sources"):
        note = re.search(r'<span class="ft-n">(.*?)</span> <span data-bench-footer>', footer(get(page)), re.S).group(1)
        assert "CC BY" not in note and "all sources" not in note.lower()


def test_no_collapsed_space_before_a_date_in_a_flex_tag():
    for name in ("landing.html", "evidence.html", "results.html"):
        src = (PKG / "templates/reviewer" / name).read_text(encoding="utf-8")
        assert " from <time" not in src, name
    assert "Planned workflow · from&nbsp;<time" in get("/")


def test_contents_nav_is_sticky_as_a_whole():
    css = (PKG / "static/reviewer.css").read_text(encoding="utf-8").split("/* ==== T-B19 round-4 panel fixes ==== */", 1)[1]
    assert "nav.toc{align-self:start;position:sticky;top:24px" in css
    assert ".rv.pg-results nav.toc ol{position:static}" in css


def test_sampling_page_uses_one_percentage_format():
    text = get("/sampling")
    body = re.sub(r"<script.*?</script>", "", text, flags=re.S)
    plan = re.search(r'<div class="planr.*?</section>', body, re.S).group()
    chart = re.search(r'<section class="blk oc".*?</section>', body, re.S).group()
    found = re.findall(r"(?<![\w.])(\d+(?:\.\d+)?)%", re.sub(r"<[^>]+>", " ", plan + chart))
    assert found and all(re.fullmatch(r"\d+\.\d", x) for x in found), found
    assert sampling.pct(0.0075) == "0.8%" and sampling.pct(1.0) == "100.0%"


def test_sampling_legend_wording():
    text = get("/sampling")
    assert "<legend><b>Bounds for the two VisureX curves</b></legend>" in text
    assert "VisureX’s bounds for the two" not in text


def test_lazy_images_load_before_print():
    js = (PKG / "static/reviewer/nav.mjs").read_text(encoding="utf-8")
    assert "beforeprint" in js and "img[loading=\"lazy\"]" in js and "loading = 'eager'" in js
    assert '<script type="module" src="/static/reviewer/nav.mjs' in (PKG / "templates/reviewer/base.html").read_text(encoding="utf-8")


def test_empty_heatmap_strip_says_no_patch_above_threshold():
    pack = load_pack()
    hot = {s["id"]: s["hot"] for s in pack.samples}
    assert hot["thread_top_000"] and hot["manipulated_front_000"]
    assert not hot["thread_side_000"] and not hot["good_000"]
    cold = get("/try?step=5&sample=thread_side_000&reveal=1&view=heat")
    assert '<span data-heat-note>No patch above threshold</span>' in cold
    warm = get("/try?step=5&sample=thread_top_000&reveal=1&view=heat")
    assert '<span data-heat-note>Coloured: patches above the threshold</span>' in warm
    photo = get("/try?step=5&sample=thread_side_000&reveal=1&view=img")
    assert "No patch above threshold" not in photo


def test_live_card_marks_the_model_stamp_and_parity_line():
    js = (PKG / "static/reviewer/live.mjs").read_text(encoding="utf-8")
    assert "setState(true" in js and "setState(false)" in js
    assert 'data-model-stamp' in (PKG / "templates/reviewer/_try_flow.html").read_text(encoding="utf-8")
    assert "data-parity" in (PKG / "templates/reviewer/_live_card.html").read_text(encoding="utf-8")


def test_overview_names_the_best_result_from_keys():
    values = load_results()
    text = get("/")
    line = re.search(r'<ul class="best" data-best data-src-scope[^>]*>(.*?)</ul>', text, re.S).group(1)
    items = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", li)).strip() for li in re.findall(r"<li[^>]*>(.*?)</li>", line, re.S)]
    d = lambda k: values[k]["display"]
    assert items == [
        "What we tested: {} test images across {} categories, plus {} in a pre-registered check".format(
            d("tested.images"), d("tested.n_categories"), d("kconfirm.n_defect")),
        "Pre-registered KolektorSDD2 check: passed, {} of {} defects caught".format(d("kconfirm.caught"), d("kconfirm.n_defect")),
        "Screw, the hardest part: Model v2 lifted it from {} to {} AUROC; at the frozen threshold about {} screw defects"
        " are caught, which is why the inspector decides".format(
            d("screw.auroc_k8"), d("acc2.mvtec_ad.cat.screw.image_auroc"), d("acc2.screw_in10")),
        "All sources"]
    assert d("tested.images") == "3,811" and d("kconfirm.n_defect") == "246" and d("acc2.screw_in10") == "6 in 10"
    assert "missed" not in line.lower()
    assert 'href="/results#prereg"' in line and 'href="/results#kconfirm"' in line and 'href="/results#tested"' in line
    ran = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", re.search(r'<p class="hl-ran".*?</p>', text, re.S).group())).strip()
    assert ran == "Built with One laptop GPU (GTX 1650, {} GB) · no training · {} good photos per part, no defect examples · {} ms per image (p95)".format(
        d("compute.fact.gpu_gb"), d("acc2.k"), d("acc2.latency_p95_ms"))
    results = get("/results")
    assert 'id="ksdd2"' in results and 'id="prereg"' in results


def test_kolektor_confirmation_card_mirrors_the_screw_card():
    """The pre-registered KolektorSDD2 result sits beside the screw MISS at the top of /results, with its caveats."""
    values = load_results()
    assert values["kconfirm.status"]["value"] == "pass"
    for key, display in (("kconfirm.caught", "188"), ("kconfirm.n_defect", "246"), ("kconfirm.recall", "76.4%"),
                         ("kconfirm.recall_lb95", "71.5%"), ("kconfirm.false_alarms", "18"),
                         ("kconfirm.n_good", "894"), ("kconfirm.false_alarm_rate", "2.0%"),
                         ("kconfirm.fa_ub95", "3.0%"), ("kconfirm.bar_caught", "185"), ("kconfirm.bar_fa", "33"),
                         ("kconfirm.threshold", "0.14642"), ("kconfirm.seed", "0"),
                         ("kconfirm.prereg_commit", "da58145"), ("kconfirm.run_commit", "58ee896"),
                         ("kconfirm.result_commit", "cad7b8a"), ("kconfirm.product_recall", "90%")):
        assert values[key]["display"] == display, key
    text = get("/results")
    assert text.index('id="prereg"') < text.index('id="kconfirm"') < text.index('id="benchmark"')
    card = re.search(r'<section class="blk prc kcf".*?</section>', text, re.S).group()
    plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", card))
    assert ("Pre-registered check on 246 never-scored KolektorSDD2 defects: 188 of 246 caught (95% lower bound "
            "71.5%), 18 of 894 good flagged. Normal images were seen earlier. Public data, not partner parts.") in plain
    for phrase in ("not fresh", "Public data, not partner parts", "below the product bar of 90% recall",
                   "stands as published, below its bar", "One run, no tuning"):
        assert phrase in plain, phrase
    sources = get("/sources")
    assert 'id="g-kconfirm"' in sources and "Pre-registered KolektorSDD2 check" in sources
