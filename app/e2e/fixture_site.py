"""Build the "data present" fixture site for the T-B11 browser tests.

Writes DIR/demo (the real screw and bottle packs, the tiny fixture model under
mvtec_screw/model, the KolektorSDD2 fixture pack) and DIR/reviewer (results.json with
the fixture keys added, explorer.json). The server then runs with
VISUREX_DEMO_DIR=DIR/demo and VISUREX_REVIEWER_DIR=DIR/reviewer.
Usage: python e2e/fixture_site.py DIR
"""
import importlib.util
import json
import shutil
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
ROOT = APP.parent
spec = importlib.util.spec_from_file_location("build_results_json", APP / "scripts/build_results_json.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)

out = Path(sys.argv[1])
shutil.rmtree(out, ignore_errors=True)
demo, reviewer = out / "demo", out / "reviewer"
# The real packs are copied without the parts the fixtures replace, so no merged real file (the real
# model, the real KolektorSDD2 cases or test sets) mixes into the fixture site (T-B16).
shutil.copytree(APP / "visurex_app/static/demo", demo,
                ignore=lambda d, names: [n for n in names if (Path(d).name, n) in
                                         {("mvtec_screw", "model"), ("mvtec_screw", "testset"), ("demo", "ksdd2")}])
shutil.copytree(APP / "tests/fixtures/live_model", demo / "mvtec_screw/model")
# The tiny fixture model's immutable expected scores were computed on bundled
# JPEG pixels. Keep that fixture isolated when the real pack switches to PNG.
# The production PNG/real-encoder parity is checked separately by live_parity.mjs.
for record in json.loads((demo / "mvtec_screw/model/parity.json").read_text(encoding="utf-8"))["rows"]:
    sample = record["sample"]
    image = demo / "mvtec_screw" / (sample + ".jpg")
    assert image.is_file(), f"Missing fixed fixture image: {sample}"
    metadata_path = demo / "mvtec_screw" / (sample + ".json")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    metadata["original"] = image.name
    metadata_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
shutil.copytree(APP / "tests/fixtures/ksdd2_pack", demo / "ksdd2")
# T-B14: the "Pick any test image" browser for both parts.
shutil.copytree(APP / "tests/fixtures/testset_screw", demo / "mvtec_screw/testset")
shutil.copytree(APP / "tests/fixtures/testset_ksdd2", demo / "ksdd2/testset")
reviewer.mkdir(parents=True)
values = json.loads((APP / "visurex_app/reviewer/results.json").read_text(encoding="utf-8"))


def add(key, value, display, source, label="published", n="", commit=None, **extra):
    values[key] = dict(value=value, display=display, source=source, source_commit=commit or "0" * 40,
                       n=n, label=label, **extra)


explorer = gen.breakdown(add, "app/tests/fixtures/breakdown")
gen.latency(add, "app/tests/fixtures/latency/latency.csv")
gen.live(add, "app/tests/fixtures/live_model")
gen.demo_part(add, "app/tests/fixtures/ksdd2_pack", "kdemo.", None)
gen.testset(add, "screw", "app/tests/fixtures/testset_screw/testset.json")
gen.testset(add, "ksdd2", "app/tests/fixtures/testset_ksdd2/testset.json")
(reviewer / "results.json").write_text(json.dumps(values, indent=2, sort_keys=True), encoding="utf-8")
(reviewer / "explorer.json").write_text(json.dumps(explorer), encoding="utf-8")
print(out)
