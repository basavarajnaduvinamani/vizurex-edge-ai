"""A deterministic test engine whose input names refer to the shared test cases."""

import json
from pathlib import Path

from .engine import EngineStatus, Quality, RawScore, Recipe, ScoreRequest

FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "tag_cases.json"


class FakeEngine:
    name = "fake"

    def __init__(self, fixture_path: Path = FIXTURES):
        self.cases = {item["id"]: item for item in json.loads(fixture_path.read_text(encoding="utf-8"))}

    def status(self, recipe: Recipe) -> EngineStatus:
        return EngineStatus("ready")

    def score(self, req: ScoreRequest) -> RawScore:
        if req.capture is None:
            raise ValueError("The fake engine accepts named test captures.")
        case = self.cases.get(req.capture.decode("ascii"))
        if case is None:
            raise ValueError("Unknown fake capture.")
        return RawScore(case["score"], None, Quality(**case["quality"]), "fixture", self.name, 0, "server")
