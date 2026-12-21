"""Spawn-isolated, fail-closed plant scoring with a per-recipe latency budget."""

import io
import multiprocessing
import sys
from collections import defaultdict, deque
from pathlib import Path
from queue import Empty, Full
from threading import RLock
from time import perf_counter
from typing import Callable

from .._repo import add_repo_root
from ..db import SQLiteDatabase
from .engine import EngineStatus, Quality, RawScore, Recipe, ScoreRequest
from .registry import load_bundle

OFF = "AI off: check by hand"


class GpuRuntime:
    def __init__(self, data_dir: Path, plant_id: str, device: str):
        import torch

        self.torch = torch
        self.device = torch.device(device)
        self.database = SQLiteDatabase(data_dir / "visurex.sqlite")
        self.recipes = data_dir / "recipes"
        self.plant_id = plant_id
        self.models = {}
        self.bundles = {}
        if self.device.type == "cuda" and not torch.cuda.is_available():
            raise RuntimeError("No CUDA device.")
        if self.device.type == "cuda":
            torch.backends.cuda.matmul.allow_tf32 = False

    def variants(self, recipe_id: int, version: int, view_id: int):
        with self.database.connection() as conn:
            row = conn.execute(
                """SELECT model,artifact_sha256,threshold,likely_threshold FROM recipe
                   WHERE plant_id=? AND id=? AND version=? AND view_id=? AND approved_at IS NOT NULL
                   AND NOT EXISTS(SELECT 1 FROM recipe_station_status s
                       WHERE s.plant_id=recipe.plant_id AND s.recipe_id=recipe.id)""",
                (self.plant_id, recipe_id, version, view_id),
            ).fetchone()
        if row is None:
            raise ValueError("No approved plant recipe.")
        digest = row["artifact_sha256"]
        if digest not in self.bundles:
            self.bundles[digest] = load_bundle(self.recipes, digest)
        bundle = self.bundles[digest]
        if bundle.model != row["model"] or (
            bundle.variants[0].threshold != row["threshold"]
            or bundle.variants[0].likely_threshold != row["likely_threshold"]
        ):
            raise ValueError("The approved recipe and bundle differ.")
        return digest, bundle

    def _prepare(self, model, key, variant):
        from numpy import load
        from torchvision import models as torchvision_models
        from visurex_fewshot.backbones import DinoV2Backbone, PatchCoreBackbone
        from visurex_fewshot.detector import DetectorConfig, KShotPatchNN

        if key in self.models:
            return self.models[key]
        weights = self.torch.load(variant.weights, map_location="cpu", weights_only=True)
        if model == "dino-knn":
            backbone = DinoV2Backbone(image_size=variant.size, pretrained=False, device=self.device)
            backbone.model.load_state_dict(weights, strict=True)
            grid = backbone.grid
            config = DetectorConfig()
        else:
            network = torchvision_models.wide_resnet50_2(weights=None)
            network.load_state_dict(weights, strict=True)
            backbone = PatchCoreBackbone(image_size=variant.size, pretrained=False, device=self.device, network=network)
            _, grid = backbone.embed(self.torch.zeros((1, 3, variant.size, variant.size), device=self.device))
            config = DetectorConfig(metric="l2", aggregation="max")
        features = load(variant.bank, allow_pickle=False)
        if features.ndim == 2:
            features = features.reshape(-1, grid[0] * grid[1], features.shape[-1])
        detector = KShotPatchNN(config, device=self.device).fit(features, grid)
        self.models[key] = backbone, detector
        return backbone, detector

    def run(self, request: ScoreRequest, variant_index: int, *, warm: bool = False):
        from PIL import Image
        from torchvision import transforms
        from backend.quality import assess_capture

        digest, bundle = self.variants(request.recipe_id, request.recipe_version, request.view_id)
        if variant_index >= len(bundle.variants):
            return None
        variant = bundle.variants[variant_index]
        image = Image.open(io.BytesIO(request.capture)).convert("RGB")
        quality = assess_capture(image) if not warm else {"passed": True, "reasons": []}
        if not quality["passed"]:
            return RawScore(None, None, Quality(False, quality["reasons"][0]), digest, "gpu-worker", 0, "server")
        backbone, detector = self._prepare(bundle.model, (digest, variant.size), variant)
        preparation = transforms.Compose([
            transforms.Resize(round(variant.size * 256 / 224)), transforms.CenterCrop(variant.size),
            transforms.ToTensor(), transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ])
        features, _ = backbone.embed(preparation(image).unsqueeze(0))
        distances = detector.patch_scores(features)
        value = float(detector.image_scores(distances, features)[0])
        return RawScore(value, distances[0].tolist(), Quality(True), digest, "gpu-worker", 0, "server")


def _child(requests, responses, factory, data_dir, plant_id, device):
    try:
        add_repo_root()
        from backend import network

        sys.path.insert(0, str(Path(network.__file__).resolve().parents[1] / "src"))
        runtime = factory(data_dir, plant_id, device)
        responses.put(("ready", ""))
    except Exception as error:
        responses.put(("off", str(error)))
        return
    while True:
        item = requests.get()
        if item is None:
            return
        req, variant, warm = item
        try:
            response = runtime.run(req, variant, warm=warm)
            responses.put(("ready", response) if response is not None else ("off", "No lower-resolution recipe."))
        except Exception as error:
            responses.put(("off", str(error)))


class GpuWorkerEngine:
    name = "gpu-worker"

    def __init__(self, data_dir: Path, plant_id: str, *, timeout: float = 30,
                 factory: Callable = GpuRuntime, _test_device: str = "cuda",
                 max_latency_ms: float = 1500, clock: Callable = perf_counter):
        self.data_dir, self.plant_id = data_dir, plant_id
        self.timeout, self.factory, self.device = timeout, factory, _test_device
        self.max_latency_ms, self.clock = max_latency_ms, clock
        self.process = None
        self.requests = self.responses = None
        self.lock = RLock()
        self.off_reason = ""
        self.samples = defaultdict(lambda: deque(maxlen=50))
        self.variant = defaultdict(int)
        self.blocked = set()

    def _ensure(self):
        if self.process is not None:
            if not self.process.is_alive():
                self.off_reason = OFF
            return
        ctx = multiprocessing.get_context("spawn")
        self.requests, self.responses = ctx.Queue(1), ctx.Queue(1)
        self.process = ctx.Process(target=_child, args=(self.requests, self.responses, self.factory,
                                   self.data_dir, self.plant_id, self.device), daemon=True)
        self.process.start()
        try:
            state, message = self.responses.get(timeout=self.timeout)
        except Empty:
            state, message = "off", "Worker startup timed out."
        if state != "ready":
            self.off_reason = message or OFF

    def status(self, recipe: Recipe) -> EngineStatus:
        if self.process is None:
            return EngineStatus("warming")
        if self.off_reason or not self.process.is_alive() or (recipe.id, recipe.version) in self.blocked:
            return EngineStatus("off", OFF)
        return EngineStatus("ready")

    def p95(self, recipe_id: int, version: int) -> float | None:
        values = sorted(self.samples[(recipe_id, version)])
        return values[max(0, (95 * len(values) + 99) // 100 - 1)] if values else None

    def _fallback(self):
        return RawScore(None, None, Quality(True, OFF), "", self.name, 0, "server")

    def score(self, req: ScoreRequest) -> RawScore:
        return self._exchange(req, warm=False)

    def score_with_recipe(self, req: ScoreRequest, approved: Recipe) -> tuple[RawScore, Recipe]:
        """Return the immutable thresholds for the resolution that produced the advice."""
        from dataclasses import replace

        with self.lock:
            raw = self.score(req)
            selected = self.variant[(req.recipe_id, req.recipe_version)]
            if raw.score is None or selected == 0:
                return raw, approved
            variant = load_bundle(self.data_dir / "recipes", raw.model_sha256).variants[selected]
            return raw, replace(approved, threshold=variant.threshold, likely_threshold=variant.likely_threshold)

    def warm(self, req: ScoreRequest) -> RawScore:
        return self._exchange(req, warm=True)

    def _exchange(self, req: ScoreRequest, *, warm: bool) -> RawScore:
        from dataclasses import replace

        key = req.recipe_id, req.recipe_version
        if req.capture is None:
            raise PermissionError("The plant worker accepts server captures only.")
        with self.lock:
            self._ensure()
            if self.off_reason or key in self.blocked:
                return self._fallback()
            active = self.variant[key]
            start = self.clock()
            try:
                self.requests.put((req, active, warm), timeout=self.timeout)
                state, result = self.responses.get(timeout=self.timeout)
            except (Empty, Full):
                self.off_reason = OFF
                if self.process.is_alive():
                    self.process.terminate()
                return self._fallback()
            if state != "ready":
                self.blocked.add(key)
                return self._fallback()
            elapsed = 1000 * (self.clock() - start)
            output = replace(result, latency_ms=elapsed)
            if not warm and output.score is not None:
                self.samples[key].append(elapsed)
                if self.p95(*key) > self.max_latency_ms:
                    self.variant[key] += 1
                    self.samples[key].clear()
                    return self._fallback()
            return output

    def close(self):
        if self.process and self.process.is_alive():
            try:
                self.requests.put_nowait(None)
            except Full:
                self.process.terminate()
            self.process.join(timeout=5)
            if self.process.is_alive():
                self.process.terminate()
                self.process.join(timeout=5)
        for pipe in (self.requests, self.responses):
            if pipe is not None:
                pipe.close()
