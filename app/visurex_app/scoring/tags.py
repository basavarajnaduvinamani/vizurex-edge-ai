"""Single authoritative mapping from score and quality to inspector advice."""

from dataclasses import dataclass
from math import isfinite
from typing import Literal

from .engine import RawScore, Recipe


@dataclass(frozen=True)
class Part:
    critical: bool = False


@dataclass(frozen=True)
class Tag:
    kind: Literal["looks_normal", "look_here", "retake", "manual"]
    strength: Literal["normal", "likely"] | None
    banner: Literal["check_fully", "your_call_first"] | None
    hidden: bool
    reason: str
    pass_cue: bool = False


def tag_for(raw: RawScore, recipe: Recipe, part: Part, *, blind: bool = False, shadow: bool = False) -> Tag:
    hidden = blind or shadow
    banner = "check_fully" if part.critical else "your_call_first" if blind else None
    if not raw.quality.ok:
        return Tag("retake", None, banner, hidden, raw.quality.reason or "Take the photo again.")
    if raw.score is None or not isfinite(raw.score):
        return Tag("manual", None, banner, hidden, raw.quality.reason or "Check by hand.")
    if raw.score >= recipe.likely_threshold:
        return Tag("look_here", "likely", banner, hidden, "Check the marked area.")
    if raw.score >= recipe.threshold:
        return Tag("look_here", "normal", banner, hidden, "Check the marked area.")
    return Tag("looks_normal", None, banner, hidden, "Check the piece.", not part.critical and not hidden)
