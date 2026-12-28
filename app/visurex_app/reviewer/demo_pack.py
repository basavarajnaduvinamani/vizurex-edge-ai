"""Read the MVTec screw demo pack (one JSON per sample, written by T-ASSETS).

Normalises it to a model stamp plus samples[] with id, label, image, heatmap,
score, threshold, tag and region. A pack that lists sha256 hashes is checked;
a mismatch marks the whole pack failed so the page shows no result.
"""
from dataclasses import dataclass, field
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import random

# VISUREX_DEMO_DIR: a fixture demo folder for the browser tests (served at /static/demo by app/main.py).
DEMO = Path(os.environ.get("VISUREX_DEMO_DIR") or Path(__file__).resolve().parents[1] / "static/demo")
PACK_DIR = DEMO / "mvtec_screw"
BOTTLE_DIR = DEMO / "mvtec_bottle"
KSDD2_DIR = DEMO / "ksdd2"
URL = "/static/demo/mvtec_screw/"
# Part switcher on Try it. prefix: results.json key prefix; axis: score-strip keys (lo, hi).
PARTS = {
    "screw": dict(noun="screw", tab="Screw", role="hardest", prefix="", axis=("text.0_13", "text.0_27"),
                  px="text.1024"),
    "bottle": dict(noun="bottle", tab="Bottle", role="easy contrast", prefix="bottle.",
                   axis=("bottle.axis.lo", "bottle.axis.hi"), px="bottle.image_px"),
    "ksdd2": dict(noun="surface", tab="KolektorSDD2", role="real production", prefix="kdemo.",
                  axis=("kdemo.axis.lo", "kdemo.axis.hi"), px="kdemo.image_px"),
}
for _key, _info in PARTS.items():
    _info.setdefault("dataset", "KolektorSDD2" if _key == "ksdd2" else "MVTec AD")
    _info.setdefault("short", "KolektorSDD2" if _key == "ksdd2" else "MVTec")
    _info.setdefault("url", {"screw": "/static/demo/mvtec_screw/", "bottle": "/static/demo/mvtec_bottle/",
                             "ksdd2": "/static/demo/ksdd2/"}[_key])
PARTS["ksdd2"]["licence"] = ("KolektorSDD2 (CC BY-NC-SA 4.0): real production images, non-commercial use; "
                             "not our partner’s parts.")
# Defective samples first (the page default is the first defective sample), then good.
ORDER = ["thread_top_000", "scratch_head_000", "thread_side_000",
         "manipulated_front_000", "good_000", "good_001"]
REGION_LABEL = {"thread_top": "thread top", "thread_side": "thread side",
                "scratch_head": "scratch head", "manipulated_front": "manipulated front"}
REGION = {"thread_top": "thread top", "thread_side": "thread side",
          "scratch_head": "head", "manipulated_front": "tip", "good": ""}
# What the heatmap shows on each fixed sample (words only; numbers come from results.json).
NOTE = {
    "thread_top_000": "Score above threshold. The heatmap marks the damaged thread near the tip, plus a smaller spot near the head. The inspector decides.",
    "scratch_head_000": "VisureX would not ask the inspector to look. The heatmap does touch the scratch on the head, but the image score stays just under the threshold.",
    "thread_side_000": "No patch crosses the threshold, so the heatmap is empty. This model does not see the damaged thread on the side.",
    "manipulated_front_000": "Score well under threshold. One small patch at one end is coloured, but not enough to flag the image.",
    "good_000": "A good screw. Score under threshold and no patch coloured. Correct.",
    "good_001": "A good screw. Score under threshold. One small patch on the shank is coloured, but not enough to flag the image. Correct.",
}
# Label rows on the score strip so that close dots do not overlap (as drawn in the mock-up).
ROW = {"thread_side_000": "dn", "manipulated_front_000": "up", "good_000": "up", "good_001": "dn"}
NAME = {"thread_top": "Thread top", "thread_side": "Thread side",
        "scratch_head": "Scratch head", "manipulated_front": "Manipulated front"}


@dataclass
class Pack:
    state: str  # "ok", "pending" or "hash"
    samples: list = field(default_factory=list)
    stamp: dict = field(default_factory=dict)
    error: str = ""
    part: str = "screw"

    @property
    def info(self):
        return PARTS[self.part]

    def get(self, sample_id):
        return next((s for s in self.samples if s["id"] == sample_id), None)

    @property
    def pieces(self):
        """Blind-check order: [(piece id, sample)], p1..pN in a fixed shuffled order (see blind_order)."""
        return [("p" + str(i), s) for i, s in enumerate(blind_order(self.samples, self.part), 1)]

    def piece(self, piece_id):
        return next((s for p, s in self.pieces if p == piece_id), None)

    def piece_of(self, sample_id):
        return next((p for p, s in self.pieces if s["id"] == sample_id), None)


BLIND_SEED = "visurex-blind-check-v1"


def mixed(order, shown):
    """A blind order is usable when good and defective pieces are spread out (no run longer than the
    counts force) and the defects are not in the order step 3 showed them."""
    good = [s["good"] for s in order]
    major, minor = max(good.count(True), good.count(False)), min(good.count(True), good.count(False))
    longest, run = 1, 1
    for a, b in zip(good, good[1:]):
        run = run + 1 if a == b else 1
        longest = max(longest, run)
    spread = longest <= -(-major // (minor + 1))
    same = [s["id"] for s in order if not s["good"]] == [s["id"] for s in shown if not s["good"]]
    return spread and not same


def blind_order(samples, part):
    """Deterministic shuffle of a pack for the blind inspector check (seeded per part, sample ids sorted first,
    so the order does not depend on file order). Re-draws with the next seed until the order is mixed."""
    ids = sorted(samples, key=lambda s: s["id"])
    for attempt in range(1000):
        order = list(ids)
        random.Random(f"{BLIND_SEED}:{part}:{attempt}").shuffle(order)
        if len(order) < 3 or mixed(order, samples):
            return order
    return ids


@lru_cache(maxsize=512)
def _size(path, mtime):
    from PIL import Image
    with Image.open(path) as image:
        return image.size


def image_size(folder, url_path):
    """(width, height) of a served pack file, so every <img> carries its real size (no layout shift)."""
    path = Path(folder) / url_path.rsplit("/", 1)[-1]
    try:
        return _size(str(path), path.stat().st_mtime_ns)
    except (OSError, ValueError):
        return (768, 768)


# T-B19: does the heatmap colour any patch? The overlays colour only patches above the threshold (README of each
# pack), in orange on a grey part. A sliver under HOT_MIN pixels is resampling edge, not a patch.
HOT_MIN = 50


@lru_cache(maxsize=512)
def _hot(overlay, original, mtime):
    from PIL import Image, ImageChops
    with Image.open(overlay) as o, Image.open(original) as a:
        o = o.convert("RGB")
        a = a.convert("RGB").resize(o.size)
        warm = ImageChops.subtract(o.getchannel("R"), o.getchannel("B")).point(lambda v: 255 if v > 60 else 0)
        grey = ImageChops.subtract(a.getchannel("R"), a.getchannel("B")).point(lambda v: 255 if v < 20 else 0)
        return sum(ImageChops.multiply(warm, grey).histogram()[255:]) >= HOT_MIN


def heat_coloured(folder, overlay, original):
    """True when the overlay colours at least one patch; True when it cannot be read (keep the default line)."""
    o, a = Path(folder) / overlay, Path(folder) / original
    try:
        return _hot(str(o), str(a), (o.stat().st_mtime_ns, a.stat().st_mtime_ns))
    except (OSError, ValueError):
        return True


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def part_dir(part):
    # Looked up at call time so tests can point PACK_DIR / BOTTLE_DIR at fixtures.
    return {"screw": PACK_DIR, "bottle": BOTTLE_DIR, "ksdd2": KSDD2_DIR}[part]


def asset_url(folder, url, name):
    """Prefer a WebP copy of a pack file when one is present: NAME_768.webp, then NAME.webp, then NAME."""
    stem = Path(name).stem
    for candidate in (stem + "_768.webp", stem + ".webp", name):
        if (Path(folder) / candidate).is_file():
            return url + candidate
    return url + name


def sized_url(folder, url, name, size, fallback):
    """NAME_<size>.webp written by scripts/build_thumbs.py (160 px thumbnail, 1024 px srcset copy), else fallback."""
    candidate = Path(name).stem + f"_{size}.webp"
    return url + candidate if (Path(folder) / candidate).is_file() else fallback


REFS_SUFFIXES = (".webp", ".jpg", ".jpeg", ".png")


def load_refs(folder=None):
    """Reference images (the k good train pieces) exported beside the pack, if present.

    Returns (names, images): names are the MVTec source files from calibration.json;
    images are the served URLs of refs/ref_NN.* (WebP preferred), empty when not exported.
    """
    folder = Path(folder or PACK_DIR)
    calib = folder / "calibration.json"
    names = json.loads(calib.read_text(encoding="utf-8")).get("references", []) if calib.is_file() else []
    refs = folder / "refs"
    images = []
    if refs.is_dir():
        stems = sorted({p.stem for p in refs.glob("ref_*") if p.suffix.lower() in REFS_SUFFIXES
                        and not p.stem.endswith("_160")})
        for stem in stems:
            path = next(refs / (stem + s) for s in REFS_SUFFIXES if (refs / (stem + s)).is_file())
            images.append(URL + "refs/" + path.name)
    return names, images


def ref_thumbs(images):
    """160 px copies of the reference images (refs/ref_NN_160.webp) where present, else the image itself."""
    out = []
    for src in images:
        name = src.rsplit("/", 1)[-1]
        thumb = Path(name).stem + "_160.webp"
        out.append(src.rsplit("/", 1)[0] + "/" + thumb if (PACK_DIR / "refs" / thumb).is_file() else None)
    return out


def generic_note(noun, good, flagged, hot=False):
    if good:
        return (f"A good {noun} flagged: a false alarm. The inspector decides." if flagged else
                f"A good {noun}. Score under threshold; a few small patches are coloured, but not enough to flag the image. Correct."
                if hot else f"A good {noun}. Score under threshold and no patch coloured. Correct.")
    return ("Score above threshold. The heatmap marks the patches furthest from the good references. The inspector decides."
            if flagged else "Score under threshold, so VisureX would not ask the inspector to look. This model misses this defect.")


def load_pack(folder=None, part="screw", axis=None):
    """axis: (lo, hi) of the score strip and meters for a non-screw part."""
    folder = Path(folder or part_dir(part))
    url = URL if part == "screw" else PARTS[part]["url"]
    noun = PARTS[part]["noun"]
    files = sorted(p for p in folder.glob("*.json") if p.name != "calibration.json") if folder.is_dir() else []
    if not files:
        return Pack("pending", part=part)
    raw = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in files}
    raw = {k: v for k, v in raw.items() if isinstance(v, dict) and "image_score" in v}
    if not raw:
        return Pack("pending", part=part)
    if part == "screw":
        ids = [i for i in ORDER if i in raw] + sorted(set(raw) - set(ORDER))
    else:
        # Defective samples first (the page default), then good, each in file order.
        ids = sorted(raw, key=lambda i: (raw[i]["defect_type"] == "good", i))
    samples = []
    for sample_id in ids:
        row = raw[sample_id]
        for name, key in ((row.get("original"), "original_sha256"), (row.get("overlay"), "overlay_sha256")):
            if key in row and (not (folder / name).is_file() or _sha256(folder / name) != row[key]):
                return Pack("hash", part=part, error=f"{name} does not match the pack hash")
        kind = row["defect_type"]
        good = kind == "good"
        flagged = bool(row["flagged"])
        number = sample_id.rsplit("_", 1)[-1]
        image, heatmap = asset_url(folder, url, row["original"]), asset_url(folder, url, row["overlay"])
        (w, h) = image_size(folder, image)
        samples.append(dict(
            w=w, h=h, id=sample_id, kind=kind, good=good, flagged=flagged,
            label="Good" if good else "Defective",
            name=(("Good " + number) if good else NAME.get(kind, kind.replace("_", " ").capitalize())) if part != "ksdd2"
            else ("Good " if good else "Defect ") + str(1 + sum(x["good"] == good for x in samples)),
            region=REGION.get(kind, kind.replace("_", " ")),
            file=row.get("file", "").replace("data/raw/mvtec_ad/", "").replace("data/raw/", ""),
            image=image, heatmap=heatmap,
            image_full=url + row["original"], heatmap_full=url + row["overlay"],
            image_sm=sized_url(folder, url, row["original"], 160, image),
            heat_sm=sized_url(folder, url, row["overlay"], 160, heatmap),
            image_lg=sized_url(folder, url, row["original"], 1024, None),
            heat_lg=sized_url(folder, url, row["overlay"], 1024, None),
            score=row["image_score"], threshold=row["threshold"],
            outcome=("Flagged" if flagged else ("Not flagged" if good else "Missed")),
            tag="Look here" if flagged else "Looks normal",
            # 0.10-0.30 score axis of the mock-up meters, in whole percent for CSS classes.
            bar=max(0, min(100, round((row["image_score"] - .1) / .2 * 100))),
            mark=max(0, min(100, round((row["threshold"] - .1) / .2 * 100))),
            # 0.13-0.27 axis of the try-it score strip.
            strip=max(0, min(100, round((row["image_score"] - .13) / .14 * 100))),
            row=ROW.get(sample_id, ""), note=NOTE.get(sample_id, ""),
            truth=("Defective · " + REGION_LABEL.get(kind, kind.replace("_", " "))) if not good else "Good",
            result=("True catch" if flagged and not good else "False alarm" if flagged else "Miss" if not good else "Correct pass"),
            result_class=("catch" if flagged and not good else "miss" if not good and not flagged else "pass" if good and not flagged else "fa"),
            near=(not good and not flagged and abs(row["image_score"] - row["threshold"]) < .01),
            hot=heat_coloured(folder, row["overlay"], row["original"]),
        ))
    if part != "screw":
        lo, hi = axis
        for sample in samples:
            for key, value in (("bar", sample["score"]), ("mark", sample["threshold"]), ("strip", sample["score"])):
                sample[key] = max(0, min(100, round((value - lo) / (hi - lo) * 100)))
            sample["note"] = generic_note(noun, sample["good"], sample["flagged"], sample["hot"])
            sample["row"] = ""
            if part == "ksdd2":
                # KolektorSDD2 labels say defective or not, no defect type.
                sample["truth"] = "Good" if sample["good"] else "Defective"
                sample["tag"] = "Look here" if sample["flagged"] else "Looks normal"
    first = raw[ids[0]]
    stamp = dict(model_sha8=first.get("encoder_sha8", ""), backbone=first.get("backbone", ""),
                 px=first.get("img_size"), k=first.get("k"), date=first.get("date", "")[:10],
                 label=first.get("label", ""), l0=(first.get("img_size"), first.get("k")) == (224, 8))
    return Pack("ok", samples, stamp, part=part)
