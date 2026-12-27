"""Responsive copies of the demo pack images (T-B15).

For every sample in each pack folder (original photo and heatmap overlay) this writes, beside the source:
  NAME_160.webp   160 px thumbnail for small boxes (piece picker, misses gallery, near miss)
  NAME_768.webp   768 px default (written only when missing, e.g. the bottle pack)
  NAME_1024.webp  1024 px copy for the hero and the step-5 viewer (srcset)
and refs/ref_NN_160.webp for the reference grid. Test sets (testset/) get NAME_160.webp thumbnails.
Copies are resized from the largest file present, never upscaled; WebP quality 82 (160 px: 80).

usage: python app/scripts/build_thumbs.py [DEMO_DIR]
"""
import json
import sys
from pathlib import Path

from PIL import Image

DEMO = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "visurex_app/static/demo"
SIZES = (160, 768, 1024)


def write(src, dest, size, quality):
    with Image.open(src) as image:
        image = image.convert("RGB")
        if max(image.size) > size:
            image.thumbnail((size, size), Image.LANCZOS)
        image.save(dest, "WEBP", quality=quality, method=6)
    return dest


def copies(folder, name, sizes=SIZES, keep_768=True):
    src = folder / name
    if not src.is_file():
        return []
    stem, out = src.stem, []
    for size in sizes:
        dest = folder / f"{stem}_{size}.webp"
        if size == 768 and dest.is_file() and keep_768:
            continue  # the pack's own 768 copy stays as exported
        out.append(write(src, dest, size, 80 if size == 160 else 82))
    return out


def main():
    made = []
    for folder in sorted(p for p in DEMO.iterdir() if p.is_dir()):
        for meta in sorted(folder.glob("*.json")):
            row = json.loads(meta.read_text(encoding="utf-8"))
            if not isinstance(row, dict) or "image_score" not in row:
                continue
            for key in ("original", "overlay"):
                if row.get(key):
                    made += copies(folder, row[key])
        refs = folder / "refs"
        for ref in sorted(refs.glob("ref_[0-9][0-9].*")) if refs.is_dir() else []:
            if ref.suffix.lower() in (".webp", ".jpg", ".jpeg", ".png") and not ref.stem.endswith("_160"):
                made += copies(refs, ref.name, sizes=(160,))
        testset = folder / "testset" / "testset.json"
        if testset.is_file():
            data = json.loads(testset.read_text(encoding="utf-8"))
            rows = data if isinstance(data, list) else next(
                (data[k] for k in ("items", "images", "samples", "rows") if k in data), [])
            for row in rows:
                name = row.get("image") or row.get("file") or row.get("original")
                if name:
                    made += copies(testset.parent, name, sizes=(160,))
    for path in made:
        print(path.relative_to(DEMO), path.stat().st_size)


if __name__ == "__main__":
    main()
