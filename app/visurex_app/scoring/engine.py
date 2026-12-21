"""The model outputs a score. The shared rule decides how to present the advice."""

from dataclasses import dataclass
from typing import Literal, Protocol

from ..settings import Settings


@dataclass(frozen=True)
class Quality:
    ok: bool
    reason: str = ""


@dataclass(frozen=True)
class ClientScore:
    model_sha256: str
    recipe_version: int
    score: float
    patch_map: list[float]
    quality: Quality
    latency_ms: float


@dataclass(frozen=True)
class ScoreRequest:
    recipe_id: int
    recipe_version: int
    view_id: int
    capture: bytes | None
    client_result: ClientScore | None

    def __post_init__(self):
        if (self.capture is None) == (self.client_result is None):
            raise ValueError("Supply one capture or one browser result.")


@dataclass(frozen=True)
class RawScore:
    score: float | None
    patch_map: list[float] | None
    quality: Quality
    model_sha256: str
    engine: str
    latency_ms: float
    trust: Literal["server", "client"]


@dataclass(frozen=True)
class EngineStatus:
    state: Literal["ready", "warming", "off"]
    reason: str = ""


@dataclass(frozen=True)
class Recipe:
    id: int
    version: int
    threshold: float
    likely_threshold: float
    model_sha256: str


class ScoringEngine(Protocol):
    name: str

    def status(self, recipe: Recipe) -> EngineStatus: ...

    def score(self, req: ScoreRequest) -> RawScore: ...


@dataclass(frozen=True)
class UnavailableEngine:
    name: str

    def status(self, recipe: Recipe) -> EngineStatus:
        return EngineStatus("off", "Comes later")

    def score(self, req: ScoreRequest) -> RawScore:
        return RawScore(None, None, Quality(True, "Comes later"), "", self.name, 0, "server")


def engine_for(settings: Settings) -> ScoringEngine:
    if settings.engine == "fake":
        from .fake import FakeEngine

        return FakeEngine()
    if settings.mode == "demo":
        from .browser_onnx import BrowserOnnxEngine

        return BrowserOnnxEngine(settings)
    from .gpu_worker import GpuWorkerEngine

    return GpuWorkerEngine(settings.data_dir, settings.plant_id)
