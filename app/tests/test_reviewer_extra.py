"""T-EXTRA: bootstrap intervals, defect types, and the optional CPU-latency / few-shot blocks.

No fixture files: the optional blocks are checked absent on the real results.json, and present by adding
made-up keys in memory only (never written to disk or to results.json)."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).parent))
from app.visurex_app.reviewer import load_results
from test_reviewer_t_b11 import check_numbers, get, section, with_results


def test_site_renders_without_cpu_latency_or_fewshot(monkeypatch):
    values = with_results(monkeypatch, {}, drop=("cpulat.", "fewshot."))
    for path in ("/", "/results", "/model"):
        text = get(path)
        assert "data-cpu-latency" not in text and 'id="fewshot"' not in text, path
        check_numbers(text, values)


def test_optional_blocks_render_when_keys_exist(monkeypatch):
    def row(value, display, source):
        return dict(value=value, display=display, source=source, source_commit="0" * 40, n="", label="development")
    cpu, few = "experiments/x/cpu_latency.json", "experiments/x/fewshot.json"
    extra = {"cpulat.p95_ms": row(1200.0, "1,200", cpu), "cpulat.p50_ms": row(900.0, "900", cpu),
             "cpulat.n_timed": row(50, "50", cpu), "cpulat.hardware": row("Laptop CPU", "Laptop CPU", cpu),
             "cpulat.bar_ms": row(2000.0, "2,000", cpu)}
    for k, v in ((1, .8), (4, .85), (8, .9)):
        extra[f"fewshot.visa_report.k{k}"] = row(v, f"{v * 100:.1f}%", few)
    values = with_results(monkeypatch, extra)
    model = get("/model")
    assert "data-cpu-latency" in model and "under the" in model
    check_numbers(model, values)
    results = get("/results")
    block = section(results, "fewshot")
    assert block and "Exploratory" in block and '<tr data-fewshot="visa_report"' in block
    check_numbers(results, values)


def test_defect_types_and_intervals():
    values = load_results()
    if "defects.n_types" not in values:
        return
    rows = [k for k in values if k.startswith("defects.type.") and k.endswith(".recall")]
    assert values["defects.n_types"]["value"] == len(rows)
    assert values["defects.n_full"]["value"] == sum(values[k]["value"] == 1 for k in rows)
    assert values["defects.n_90"]["value"] == sum(values[k]["value"] >= .9 for k in rows)
    assert values["defects.n_defects"]["value"] == values["acc2.mvtec_ad.n_defect"]["value"]
    text = get("/results")
    block = section(text, "defects")
    assert block and 'id="defects"' in block and "<details" in block
    hardest = re.search(r"<table[^>]*data-defects-hardest.*?</table>", block, re.S).group()
    assert hardest.count("<tr data-dtype") == 6
    assert hardest.index("cable.cable_swap") < hardest.index("screw.")
    for d in ("visa_report", "mvtec_ad", "ksdd2"):
        lo, hi = values[f"acc2.{d}.ci95_lo"]["value"], values[f"acc2.{d}.ci95_hi"]["value"]
        assert lo / 100 <= values[f"acc2.{d}.macro_auroc"]["value"] <= hi
    # On par, never "beats": the published 16-reference number sits inside our VisA interval.
    assert "on par with the published AnomalyDINO" in text and "beats anomalydino" not in text.lower()
    assert text.count("data-hl-ci") == 3
