"""Station re-placement decision from repeated scores of two physical pieces."""

from dataclasses import dataclass
from math import isfinite
from statistics import median

FAIL_COPY = "The bench moves the score more than the defect does. Fix the jig or light first."


@dataclass(frozen=True)
class ReplacementResult:
    passed: bool
    spread: float
    gap: float
    limit: float
    reason: str


def replacement_result(good_scores: list[float], defect_scores: list[float]) -> ReplacementResult:
    if len(good_scores) != 10 or len(defect_scores) != 10 or not all(
        isfinite(score) for score in good_scores + defect_scores
    ):
        raise ValueError("Record ten finite scores for each piece.")
    spread = max(max(good_scores) - min(good_scores), max(defect_scores) - min(defect_scores))
    gap = median(defect_scores) - median(good_scores)
    limit = gap / 3
    passed = gap > 0 and spread <= limit
    return ReplacementResult(passed, spread, gap, limit, "" if passed else FAIL_COPY)
