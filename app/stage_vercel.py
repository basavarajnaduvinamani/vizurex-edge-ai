"""Create a fresh Vercel upload directory using the existing project link."""
from pathlib import Path
import shutil
import argparse

root = Path(__file__).resolve().parent.parent
parser = argparse.ArgumentParser()
parser.add_argument("--name", default="demo-sprint-vercel")
args = parser.parse_args()
if not args.name.replace("-", "").isalnum():
    raise SystemExit("Use a deployment folder name made of letters, digits and hyphens")
stage = root / "artifacts" / args.name
classic = root / "artifacts/onboarding/dist"
link = root / "artifacts/platform/release/.vercel/project.json"
for required in ("index.html", "core.mjs", "score.onnx", "dinov2-vits14.onnx"):
    if not (classic / required).is_file():
        raise SystemExit(f"Missing classic asset: {required}")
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
    if not (runtime / "ort.webgpu.min.mjs").is_file():
        raise SystemExit("Run `npm run build:ort` in app/ first: the live run needs the self-hosted runtime")
    shutil.copytree(live_model, stage / "public/static/demo/mvtec_screw/model")
    for heavy in stage.glob("app/visurex_app/static/demo/mvtec_screw/model/*"):
        if heavy.name not in ("bank.json", "parity.json"):
            heavy.unlink()
if (runtime / "ort.min.js").is_file():
    shutil.copytree(runtime, stage / "public/static/ort")
shutil.copytree(classic, stage / "public/classic", ignore=shutil.ignore_patterns(
    "vercel.json", "README.md", "node_modules", ".vercel"))
source = root / "deploy/onboarding"
for name in ("index.html", "app.mjs", "core.mjs", "style.css", "icon.svg"):
    shutil.copyfile(source / name, stage / "public/classic" / name)
# Vercel can serve the static index at /classic without the trailing slash.
# Give both forms the same asset root, including the runtime's WASM loader.
classic_index = stage / "public/classic/index.html"
classic_index.write_text(classic_index.read_text(encoding="utf-8").replace(
    "<head>", '<head>\n  <base href="/classic/">', 1), encoding="utf-8")
classic_script = stage / "public/classic/app.mjs"
classic_script.write_text(classic_script.read_text(encoding="utf-8").replace(
    "new URL('ort/',location.href)", "new URL('ort/',document.baseURI)"), encoding="utf-8")
for name in ("fonts", "licenses"):
    shutil.copytree(source / name, stage / "public/classic" / name, dirs_exist_ok=True)
for source_file in (source / "platform").glob("*.mjs"):
    if source_file.name not in {"verify-platform.mjs", "compile-schemas.mjs"}:
        shutil.copyfile(source_file, stage / "public/classic/platform" / source_file.name)
(stage / ".vercel").mkdir()
shutil.copyfile(link, stage / ".vercel/project.json")
shutil.copyfile(root / "app/vercel.json", stage / "vercel.json")
print(stage)
