import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

from visurex_app.scoring.engine import Quality, RawScore, Recipe, ScoreRequest
from visurex_app.scoring.gpu_worker import GpuWorkerEngine
from visurex_app.scoring.registry import load_bundle

REPO = Path(__file__).resolve().parents[2]
RECIPE = Recipe(1, 1, 0.5, 0.7, "fixture")
REQUEST = ScoreRequest(1, 1, 1, b"fixture", None)


class TinyRuntime:
    def __init__(self, path, plant, device):
        if device != "cpu":
            raise RuntimeError("CUDA unavailable in the injected fixture.")

    def run(self, request, variant_index, *, warm=False):
        if variant_index > 0:
            return None
        return RawScore(0.2, [0.2], Quality(True), "fixture", "gpu-worker", 0, "server")


def test_device_param_defaults_cpu():
    torch = pytest.importorskip("torch")
    pytest.importorskip("faiss")
    sys.path.insert(0, str(REPO / "src"))
    from visurex_fewshot.detector import DetectorConfig, KShotPatchNN

    assert KShotPatchNN(DetectorConfig()).device == torch.device("cpu")


def test_existing_fewshot_tests_unchanged():
    if not all(importlib.util.find_spec(name) for name in ("torch", "faiss", "timm", "sklearn")):
        pytest.skip("Research CPU dependencies are not installed in this environment.")
    subprocess.run([sys.executable, str(REPO / "scripts" / "test_fewshot.py")], check=True, timeout=180)


def test_worker_roundtrip_cpu(tmp_path):
    engine = GpuWorkerEngine(tmp_path, "test", factory=TinyRuntime, _test_device="cpu")
    try:
        assert engine.warm(REQUEST).score == 0.2
        assert engine.score(REQUEST).trust == "server"
        assert engine.status(RECIPE).state == "ready"
        assert engine.p95(1, 1) >= 0
    finally:
        engine.close()


def test_worker_off_when_over_budget(tmp_path):
    ticks = iter((0, 2, 3, 4))
    engine = GpuWorkerEngine(tmp_path, "test", factory=TinyRuntime, _test_device="cpu", clock=lambda: next(ticks))
    try:
        assert engine.score(REQUEST).score is None
        assert engine.score(REQUEST).score is None
        assert engine.status(RECIPE).state == "off"
    finally:
        engine.close()


def test_worker_off_without_cuda_in_plant(tmp_path):
    engine = GpuWorkerEngine(tmp_path, "test", factory=TinyRuntime)
    try:
        assert engine.score(REQUEST).score is None
        assert engine.status(RECIPE).state == "off"
    finally:
        engine.close()


def test_registry_sha_mismatch_refuses(tmp_path):
    blob = b"test asset"
    digest = hashlib.sha256(blob).hexdigest()
    manifest = json.dumps({
        "model": "dino-knn", "files": {"weights.pth": digest, "bank.npy": digest},
        "variants": [{"size": 224, "threshold": 0.3, "likely_threshold": 0.4,
                      "weights": "weights.pth", "bank": "bank.npy"}],
    }).encode()
    identifier = hashlib.sha256(manifest).hexdigest()
    root = tmp_path / identifier
    root.mkdir()
    (root / "manifest.json").write_bytes(manifest)
    (root / "weights.pth").write_bytes(blob)
    (root / "bank.npy").write_bytes(blob)
    assert load_bundle(tmp_path, identifier).variants[0].size == 224
    (root / "bank.npy").write_bytes(b"altered")
    with pytest.raises(ValueError, match="checksum mismatch"):
        load_bundle(tmp_path, identifier)
