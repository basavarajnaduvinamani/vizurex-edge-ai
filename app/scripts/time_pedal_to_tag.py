"""Replay labelled-as-sample files through the plant worker. No capture hardware is used."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from statistics import median

from visurex_app.scoring.engine import ScoreRequest
from visurex_app.scoring.gpu_worker import GpuWorkerEngine
from visurex_app.settings import Settings


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--recipe", type=int, required=True)
    parser.add_argument("--version", type=int, required=True)
    parser.add_argument("--view", type=int, required=True)
    parser.add_argument("--images", type=Path, nargs="+", required=True)
    args = parser.parse_args()
    settings = Settings.from_env(mode="plant")
    worker = GpuWorkerEngine(settings.data_dir, settings.plant_id)
    samples = []

    def request(path):
        return ScoreRequest(args.recipe, args.version, args.view, path.read_bytes(), None)

    try:
        warm = worker.warm(request(args.images[0]))
        if warm.score is None:
            raise SystemExit(f"Warmup did not produce a score. {worker.off_reason}")
        for path in args.images:
            result = worker.score(request(path))
            samples.append({
                "image": path.name, "ms": result.latency_ms if result.score is not None else None,
                "quality_passed": result.quality.ok, "reason": result.quality.reason,
            })
    finally:
        worker.close()
    accepted = sorted(x["ms"] for x in samples if x["ms"] is not None)
    stats = {
        "recipe": args.recipe, "version": args.version, "view": args.view,
        "definition": "Local generated or owner-supplied capture replay, excluding physical pedal and camera.",
        "attempted": len(samples), "scored": len(accepted),
        "p50_ms": median(accepted) if accepted else None,
        "p95_ms": accepted[(95 * len(accepted) + 99) // 100 - 1] if accepted else None,
        "samples": samples,
    }
    key = datetime.now(timezone.utc).strftime("%Y-%m-%d-%H%M%S-%f")
    output = settings.data_dir / "timing" / f"{key}.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as stream:
        json.dump(stats, stream, indent=2)
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
