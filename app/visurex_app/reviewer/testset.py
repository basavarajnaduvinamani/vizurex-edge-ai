"""Optional full test set for Try it step 5 ("Pick any test image"), T-B14.

Read from <pack>/testset/testset.json when that file exists (the MVTec screw export writes ids t001..t160;
KolektorSDD2 may follow). The reader accepts a list of items or {"items" | "images" | "samples" | "rows": [...]},
with per item: id, label ("good" / "defective", or good: bool), defect type, recorded score, threshold (or one
top-level threshold), image and overlay file names (relative to the testset folder). Ids must be opaque
(t + digits) so nothing in a URL or the markup names the defect before the inspector decides.
"""
from dataclasses import dataclass, field
from functools import lru_cache
import json
from pathlib import Path
import re

from . import demo_pack

ID = re.compile(r"t(\d{1,4})")
GOOD_LABELS = {"good", "ok", "normal", "pass", "0", "false"}
PAGE_SIZE = 24


@dataclass
class TestSet:
    part: str
    folder: Path
    items: list = field(default_factory=list)
    threshold: float = 0.0
    source: str = ""

    def get(self, tid):
        return next((i for i in self.items if i["id"] == tid), None)


def folder_for(part):
    return demo_pack.part_dir(part) / "testset" if part in ("screw", "ksdd2") else None


def _first(row, *keys, default=None):
    for key in keys:
        if row.get(key) not in (None, ""):
            return row[key]
    return default


def parse(data, part, folder):
    """Normalise testset.json; raises ValueError when an item is unusable (the page then hides the browser)."""
    rows = data if isinstance(data, list) else _first(data, "items", "images", "samples", "rows", default=[])
    top = data.get("threshold") if isinstance(data, dict) else None
    items = []
    for row in rows:
        tid = str(row.get("id", ""))
        if not ID.fullmatch(tid):
            raise ValueError(f"test image id {tid!r} is not opaque (t + digits)")
        label = _first(row, "label", "truth", default=None)
        good = bool(row["good"]) if "good" in row else str(label).strip().lower() in GOOD_LABELS
        defect = str(_first(row, "defect_type", "type", "defect", default="good" if good else "")) or ""
        score = float(_first(row, "score", "recorded_score", "image_score"))
        threshold = float(_first(row, "threshold", default=top))
        image = _first(row, "image", "file", "original")
        overlay = _first(row, "overlay", "heatmap", default=image)
        full = _first(row, "image_full", "full", default=image)
        for name in (image, overlay, full):
            path = (folder / name).resolve()
            if not path.is_relative_to(folder.resolve()) or not path.is_file():
                raise ValueError(f"{tid}: {name} is missing")
        flagged = score > threshold
        items.append(dict(id=tid, num=int(ID.fullmatch(tid).group(1)), good=good, defect=defect, score=score,
                          threshold=threshold, flagged=flagged, files=dict(image=image, heat=overlay, full=full),
                          result_class=("catch" if flagged and not good else "miss" if not good else
                                        "fa" if flagged else "pass"),
                          result=("True catch" if flagged and not good else "Miss" if not good else
                                  "False alarm" if flagged else "Correct pass")))
    if not items:
        raise ValueError("testset.json lists no images")
    items.sort(key=lambda i: i["num"])
    if len({i["id"] for i in items}) != len(items):
        raise ValueError("testset.json repeats an id")
    threshold = float(top) if top is not None else items[0]["threshold"]
    return items, threshold


@lru_cache(maxsize=8)
def _load(path, mtime, part):
    folder = Path(path).parent
    try:
        items, threshold = parse(json.loads(Path(path).read_text(encoding="utf-8")), part, folder)
    except (OSError, ValueError, KeyError, TypeError) as error:
        return None, str(error)
    return TestSet(part, folder, items, threshold), ""


def load_testset(part):
    """The part's test set, or None when testset.json is absent or unusable."""
    folder = folder_for(part)
    path = folder / "testset.json" if folder else None
    if not path or not path.is_file():
        return None
    testset, _error = _load(str(path), path.stat().st_mtime_ns, part)
    return testset
