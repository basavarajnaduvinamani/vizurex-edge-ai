"""Read the MVTec screw demo pack (one JSON per sample, written by T-ASSETS).

Normalises it to a model stamp plus samples[] with id, label, image, heatmap,
score, threshold, tag and region. A pack that lists sha256 hashes is checked;
a mismatch marks the whole pack failed so the page shows no result.
"""
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path

PACK_DIR = Path(__file__).resolve().parents[1] / "static/demo/mvtec_screw"
URL = "/static/demo/mvtec_screw/"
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
    "good_001": "A good screw. Score under threshold and no patch coloured. Correct.",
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

    def get(self, sample_id):
        return next((s for s in self.samples if s["id"] == sample_id), None)


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_pack(folder=None):
    folder = Path(folder or PACK_DIR)
    files = sorted(p for p in folder.glob("*.json") if p.name != "calibration.json") if folder.is_dir() else []
    if not files:
        return Pack("pending")
    raw = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in files}
    ids = [i for i in ORDER if i in raw] + sorted(set(raw) - set(ORDER))
    samples = []
    for sample_id in ids:
        row = raw[sample_id]
        for name, key in ((row.get("original"), "original_sha256"), (row.get("overlay"), "overlay_sha256")):
            if key in row and (not (folder / name).is_file() or _sha256(folder / name) != row[key]):
                return Pack("hash", error=f"{name} does not match the pack hash")
        kind = row["defect_type"]
        good = kind == "good"
        flagged = bool(row["flagged"])
        number = sample_id.rsplit("_", 1)[-1]
        samples.append(dict(
            id=sample_id, kind=kind, good=good, flagged=flagged,
            label="Good" if good else "Defective",
            name=("Good " + number) if good else NAME.get(kind, kind.replace("_", " ").capitalize()),
            region=REGION.get(kind, kind.replace("_", " ")),
            file=row.get("file", "").replace("data/raw/mvtec_ad/", ""),
            image=URL + Path(row["original"]).stem + "_768.webp",
            heatmap=URL + Path(row["overlay"]).stem + "_768.webp",
            image_full=URL + row["original"], heatmap_full=URL + row["overlay"],
            score=row["image_score"], threshold=row["threshold"],
            outcome=("Flagged" if flagged else ("Not flagged" if good else "Missed")),
            tag=("Look here: " + REGION.get(kind, kind)) if flagged else "Looks normal",
            # 0.10-0.30 score axis of the mock-up meters, in whole percent for CSS classes.
            bar=max(0, min(100, round((row["image_score"] - .1) / .2 * 100))),
            mark=max(0, min(100, round((row["threshold"] - .1) / .2 * 100))),
            # 0.13-0.27 axis of the try-it score strip.
            strip=max(0, min(100, round((row["image_score"] - .13) / .14 * 100))),
            row=ROW.get(sample_id, ""), note=NOTE.get(sample_id, ""),
            truth=("Defective · " + REGION_LABEL.get(kind, kind.replace("_", " "))) if not good else "Good",
            result=("True catch" if flagged and not good else "False alarm" if flagged else "Missed" if not good else "Correct pass"),
            result_class=("catch" if flagged and not good else "miss" if not good and not flagged else "pass" if good and not flagged else "fa"),
            near=(not good and not flagged and abs(row["image_score"] - row["threshold"]) < .01),
        ))
    first = raw[ids[0]]
    stamp = dict(model_sha8=first.get("encoder_sha8", ""), backbone=first.get("backbone", ""),
                 px=first.get("img_size"), k=first.get("k"), date=first.get("date", "")[:10],
                 label=first.get("label", ""), l0=(first.get("img_size"), first.get("k")) == (224, 8))
    return Pack("ok", samples, stamp)
