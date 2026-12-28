"""What held us back, and what's next (id compute): presence on /results, /model and /sources, the chips, and a source link on every projected number."""
import re
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).parent))
from app.main import app
from app.visurex_app.reviewer import load_results
from test_reviewer_t_b11 import check_numbers, section

LABEL = "Projection: published results of the same method family at the same reference budget, not yet run by us."


def get(path):
    return TestClient(app).get(path).text


def test_section_sits_after_accuracy_v2_and_before_the_details():
    text = get("/results")
    block = section(text, "cmp")
    assert block and "What held us back, and what’s next" in block
    at = text.index('class="blk cmp"')
    assert at < text.index('class="blk resn"')
    if 'id="acc2"' in text:
        assert text.index('id="acc2"') < at
    assert text.index('id="kconfirm"') < at
    assert 'href="#compute"' in text
    check_numbers(text, load_results())


def test_labels_and_chips_distinguish_confirmed_development_projection():
    block = section(get("/results"), "cmp")
    assert LABEL in " ".join(re.sub(r"<[^>]+>", "", block).split())
    for kind, word in (("conf", "Confirmed"), ("dev", "Development"), ("proj", "Projection")):
        assert f'data-chip="{kind}">{word}<' in block, kind
    for heading in ("Constraints we worked under", "Where we are", "If given a modern GPU, we project", "If given parts, defects and a blind test", "Next phase"):
        assert heading in block
    assert "run-once test" in block
    values = load_results()
    for key in ("compute.dev.visa_tune_k8", "compute.dev.visa_tune_k16", "compute.pub.adino_visa_k8", "compute.pub.adino_visa_k16"):
        assert f'data-src="{key}">{values[key]["display"]}<' in block, key
    if "acc2.status" not in values:
        assert "confirmed numbers land with the frozen run" in block


def test_every_projected_number_has_a_source_link():
    values = load_results()
    block = section(get("/results"), "cmp")
    table = re.search(r'<table class="t num cmpt".*?</table>', block, re.S).group()
    assert table.count("<tr data-step=") == 3
    proj = [k for k in values if k.startswith("compute.proj.")]
    assert proj
    for key in proj:
        assert values[key]["evidence"].startswith("https://"), key
        assert values[key]["label"] == "projection"
    for row in re.findall(r"<tr data-step.*?</tr>", table, re.S):
        for cell in re.findall(r'<td class="r">(.*?)</td>', row, re.S):
            keys = re.findall(r'data-src="(compute\.proj\.[^"]+)"', cell)
            assert keys, cell
            for key in keys:
                assert f'data-ev="{key[len("compute."):]}" href="{values[key]["evidence"]}"' in cell, key
    for key in proj:
        if f'data-src="{key}"' in block:
            assert values[key]["evidence"] in block, key


def test_model_pointer_and_sources_entry():
    model = get("/model")
    assert "data-cmp-pointer" in model and 'href="/results#compute"' in model
    sources = get("/sources")
    assert 'id="g-compute"' in sources and "What held us back" in sources
    assert 'id="k-compute.proj.full_visa"' in sources
    check_numbers(model, load_results())


def test_no_hype_words_or_names():
    block = section(get("/results"), "cmp").lower()
    for word in ("revolutionary", "game-changing", "cutting-edge", "world-class", "unprecedented", "guaranteed", "viraj"):
        assert word not in block, word


def test_constraints_given_rows_and_milestones():
    values = load_results()
    block = section(get("/results"), "cmp")
    for con in ("compute", "data", "capture", "time", "seen"):
        assert f'data-con="{con}"' in block, con
    for row in ("parts", "defects", "ad2", "gpu"):
        assert f'data-given="{row}"' in block, row
    assert re.findall(r'<li data-ms="(\w+)"', block) == ["jan", "feb", "mar", "apr", "may"]
    assert block.count('data-chip="plan">Planned<') >= 5
    lb = values["compute.plan.claim_lb95"]
    assert lb["value"] >= values["compute.plan.bar_recall"]["value"] and lb["source"].startswith("computed:")
    assert f'data-src="compute.plan.claim_lb95">{lb["display"]}<' in block
    if "kconfirm.caught" in values:
        given = re.search(r'<tr data-given="parts">.*?</tr>', block, re.S).group()
        assert 'data-src="kconfirm.caught"' in given and 'data-src="compute.plan.bar_lb"' in given
    assert "pre-registered, run-once test" in block
    assert not re.search(r"\brs\.? ?\d", block.lower())
    for name in ("kumar", "raghu", "arkaprava"):
        assert name not in block.lower(), name


def test_capture_and_data_subsection():
    values = load_results()
    block = section(get("/results"), "cmp")
    cap = re.search(r'<div class="cmp-cap".*?</ol></div>', block, re.S).group()
    assert "Capture and data: what really limits detection quality" in cap
    for part in ("angle", "evidence", "two300", "refs", "defects", "lesson", "projection"):
        assert f'data-cap="{part}"' in cap, part
    lb = values["compute.plan.lb_all_of_small"]
    assert lb["value"] < values["compute.plan.bar_recall"]["value"] and lb["source"].startswith("computed:")
    for key in ("compute.plan.lb_all_of_small", "compute.dev.visa_tune_k8", "compute.dev.visa_tune_k16",
                "compute.proj.full_visa", "compute.fact.fullshot_done", "mvtec.cat.bottle.auroc_k8", "screw.auroc_k8"):
        assert f'data-src="{key}">{values[key]["display"]}<' in cap, key
    # References improve accuracy; defects only make the claim provable. Never mixed up.
    refs = re.search(r'<li data-cap="refs">.*?</li>', cap, re.S).group()
    defects = re.search(r'<li data-cap="defects">.*?</li>', cap, re.S).group()
    assert "good reference" in refs and "defect" not in refs.lower().replace("defects", "")
    assert "not to improve it" in defects and "not a GPU" in defects
    assert "not yet measured" in cap and "no single general model" not in block
