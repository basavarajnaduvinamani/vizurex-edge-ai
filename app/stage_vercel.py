"""Create a fresh Vercel upload directory using the existing project link."""
from pathlib import Path
import json
import shutil
import argparse

root = Path(__file__).resolve().parent.parent
parser = argparse.ArgumentParser()
parser.add_argument("--name", default="demo-sprint-vercel")
args = parser.parse_args()
if not args.name.replace("-", "").isalnum():
    raise SystemExit("Use a deployment folder name made of letters, digits and hyphens")
stage = root / "artifacts" / args.name
link = root / "artifacts/platform/release/.vercel/project.json"
if not link.is_file():
    raise SystemExit("Missing existing project link")
stage.mkdir(parents=True, exist_ok=False)
shutil.copytree(root / "app", stage / "app", ignore=shutil.ignore_patterns(
    "__pycache__", "test_*.py", "walkthrough.mjs", "stage_vercel.py", "node_modules",
    "data", "*.sqlite*", "*.egg-info", "e2e", "tests", "static-tests",
    "test-results", "playwright-report", "demo-pack", "ort"))
shutil.copyfile(root / "app/requirements.txt", stage / "requirements.txt")
(stage / "index.py").write_text("from app.main import app\n", encoding="utf-8")
pack = root / "app/visurex_app/static/demo-pack"
runtime = root / "app/visurex_app/static/ort"
live_model = root / "app/visurex_app/static/demo/mvtec_screw/model"
if (pack / "manifest.json").is_file() and (runtime / "ort.min.js").is_file():
    shutil.copytree(pack, stage / "public/static/demo-pack")
    shutil.copyfile(pack / "manifest.json", stage / "app/visurex_app/demo_pack_manifest.json")
if (live_model / "bank.json").is_file():
    # Try-it live run (T-B11): the model files and the self-hosted runtime go to the static CDN,
    # not into the Python function; the function keeps bank.json and parity.json for the page.
    required_runtime = ("ort.min.js", "ort-wasm-simd-threaded.wasm", "ort-wasm-simd-threaded.mjs",
                        "ort.webgpu.min.mjs", "ort-wasm-simd-threaded.jsep.mjs", "ort-wasm-simd-threaded.jsep.wasm", "wasm.json")
    missing_runtime = [name for name in required_runtime if not (runtime / name).is_file()]
    if missing_runtime:
        raise SystemExit("Run `npm run build:ort` in app/ first; missing self-hosted runtime files: " + ", ".join(missing_runtime))
    runtime_metadata = json.loads((runtime / "wasm.json").read_text(encoding="utf-8"))
    if any(not (runtime / part["file"]).is_file() for part in runtime_metadata.get("parts", [])):
        raise SystemExit("Missing declared runtime chunk; run `npm run build:ort` in app/ first")
    metadata = json.loads((live_model / "bank.json").read_text(encoding="utf-8"))
    # Keep unsplit source files for research tools, but send only declared
    # checksum-verified chunks to the CDN when the browser uses chunk delivery.
    chunked_files = [spec["file"] for key in ("encoder", "bank")
                     if isinstance((spec := metadata.get(key)), dict) and spec.get("parts")]
    shutil.copytree(live_model, stage / "public/static/demo/mvtec_screw/model",
                    ignore=shutil.ignore_patterns(*chunked_files))
    # Match the canonical payload-size definition used by build_results_json.py.
    canonical_metadata = (live_model / "bank.json").read_bytes().replace(b"\r\n", b"\n")
    (stage / "public/static/demo/mvtec_screw/model/bank.json").write_bytes(canonical_metadata)
    (stage / "app/visurex_app/static/demo/mvtec_screw/model/bank.json").write_bytes(canonical_metadata)
    for heavy in stage.glob("app/visurex_app/static/demo/mvtec_screw/model/*"):
        if heavy.name not in ("bank.json", "parity.json"):
            heavy.unlink()
if (runtime / "ort.min.js").is_file():
    runtime_metadata = json.loads((runtime / "wasm.json").read_text(encoding="utf-8"))
    omitted = [runtime_metadata["file"]] if runtime_metadata.get("parts") else []
    shutil.copytree(runtime, stage / "public/static/ort", ignore=shutil.ignore_patterns(*omitted))
# T-B14: the classic single-photo page is no longer staged; the hosted app redirects /classic* to /.
(stage / ".vercel").mkdir()
shutil.copyfile(link, stage / ".vercel/project.json")
shutil.copyfile(root / "app/vercel.json", stage / "vercel.json")
print(stage)
