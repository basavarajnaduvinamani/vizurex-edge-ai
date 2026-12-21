"""Accept generated-sample browser scores, with client trust recorded explicitly."""

import json
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field

from ..settings import Settings
from .engine import EngineStatus, Quality, RawScore, Recipe, ScoreRequest

PACKAGE = Path(__file__).resolve().parents[1]
STUB_SHA = "0" * 64


class BrowserQuality(BaseModel):
    ok: bool
    reason: str = Field(default="", max_length=160)


class BrowserPayload(BaseModel):
    view: str
    sample: str
    model_sha256: str = Field(pattern="^[0-9a-f]{64}$")
    recipe_version: int = Field(gt=0)
    score: float = Field(allow_inf_nan=False, ge=0)
    patch_map: list[float] = Field(min_length=256, max_length=256)
    quality: BrowserQuality
    latency_ms: float = Field(allow_inf_nan=False, ge=0)
    stub: bool = False


def load_manifest(*, stub: bool = False) -> dict:
    if stub:
        return {
            "model_sha256": STUB_SHA,
            "views": {"washer": {
                "id": 1, "version": 1, "threshold": 0.4, "likely_threshold": 0.8,
                "samples": {
                    "washer-normal": {"file": "washer-normal.png", "score": 0.2},
                    "washer-scratch": {"file": "washer-defect.png", "score": 0.6},
                },
            }},
        }
    paths = (PACKAGE / "static/demo-pack/manifest.json", PACKAGE / "demo_pack_manifest.json")
    for path in paths:
        if path.is_file():
            return _read_manifest(path, path.stat().st_mtime_ns)
    return {}


@lru_cache(maxsize=4)
def _read_manifest(path: Path, _timestamp: int) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_browser_score(payload: BrowserPayload, manifest: dict, settings: Settings) -> tuple[RawScore, Recipe]:
    if settings.mode != "demo":
        raise PermissionError("Plant mode does not accept browser scores.")
    view = manifest.get("views", {}).get(payload.view)
    if not view or payload.sample not in view["samples"]:
        raise ValueError("Choose a generated sample in the current pack.")
    recipe = Recipe(view["id"], view["version"], view["threshold"], view["likely_threshold"],
                    manifest["model_sha256"])
    if payload.model_sha256 != recipe.model_sha256 or payload.recipe_version != recipe.version:
        raise ValueError("The browser and server recipe versions differ.")
    if any(not 0 <= value < float("inf") for value in payload.patch_map):
        raise ValueError("Patch values must be finite distances.")
    return RawScore(
        payload.score, payload.patch_map, Quality(payload.quality.ok, payload.quality.reason),
        payload.model_sha256, "browser-onnx", payload.latency_ms, "client",
    ), recipe


class BrowserOnnxEngine:
    name = "browser-onnx"

    def __init__(self, settings: Settings, manifest: dict | None = None):
        if settings.mode != "demo":
            raise PermissionError("Plant mode does not accept browser scores.")
        self.manifest = load_manifest() if manifest is None else manifest

    def status(self, recipe: Recipe) -> EngineStatus:
        return EngineStatus("ready") if self.manifest else EngineStatus("off", "Demo pack pending")

    def score(self, req: ScoreRequest) -> RawScore:
        from math import isfinite

        client = req.client_result
        if client is None:
            raise ValueError("The browser engine needs a browser result.")
        view = next((item for item in self.manifest.get("views", {}).values() if item["id"] == req.view_id), None)
        if (not view or client.model_sha256 != self.manifest["model_sha256"]
                or client.recipe_version != req.recipe_version or view["version"] != req.recipe_version
                or len(client.patch_map) != 256 or not isfinite(client.score)
                or any(not isfinite(value) for value in client.patch_map)):
            raise ValueError("Browser score does not match the generated demo recipe.")
        return RawScore(client.score, client.patch_map, client.quality, client.model_sha256, self.name,
                        client.latency_ms, "client")
