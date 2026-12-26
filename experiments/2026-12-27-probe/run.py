"""Run the screw-only exploratory probe. Store one checkpoint per device and seed."""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
from PIL import Image
from sklearn.metrics import roc_auc_score
import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from visurex_fewshot import data
from visurex_fewshot.backbones import DinoV2Backbone
from visurex_fewshot.detector import DetectorConfig, KShotPatchNN


def choices(test_rows):
    """Interleave good and defective indices for the timing sample."""
    good = [i for i, row in enumerate(test_rows) if row[1] == "good"]
    bad = [i for i, row in enumerate(test_rows) if row[1] != "good"]
    sample = [i for pair in zip(good[:10], bad[:10]) for i in pair]
    return sample


def prepare(backbone, transform, path, rotate):
    with Image.open(path) as source:
        image = source.convert("RGB")
    images = [image]
    if rotate:
        from src.utils import augment_image
        images = [Image.fromarray(view) for view in augment_image(np.asarray(image))]
    features = []
    for view in images:
        tokens, _ = backbone.embed(transform(view).unsqueeze(0))
        features.append(tokens)
    return np.concatenate(features)


def analysis(scores, labels):
    good, bad = np.sort(scores[~labels]), scores[labels]
    output = {"n_good": len(good), "n_defect": len(bad),
              "auroc": roc_auc_score(labels, scores)}
    for pct in (1, 5):
        limit = math.floor(pct * len(good) / 100)
        threshold = float(good[-limit - 1])
        output.update({f"tau_{pct}": threshold,
                       f"recall_{pct}": float(np.mean(bad > threshold)),
                       f"fa_{pct}": float(np.mean(good > threshold))})
    return output


def intervals(scores, labels):
    rng = np.random.default_rng(20261227)
    good, bad = scores[~labels], scores[labels]
    bootstrap = []
    for _ in range(1000):
        draw = np.concatenate((rng.choice(good, len(good)), rng.choice(bad, len(bad))))
        result = analysis(draw, np.arange(len(draw)) >= len(good))
        bootstrap.append([result[key] for key in ("auroc", "recall_1", "recall_5")])
    bounds = np.quantile(bootstrap, [.025, .975], axis=0)
    return {key + "_ci": bounds[:, i].tolist()
            for i, key in enumerate(("auroc", "recall_1", "recall_5"))}


def record(args, method, shots, seed, refs, scores, labels, times):
    row = {"method": method, "k": shots, "seed": seed, "device": args.device,
           "execution_commit": args.execution_commit, "command": args.command,
           "references": [Path(path).name for path in refs], "timing_n": len(times),
           "median_ms": float(np.median(times))}
    draw = np.random.default_rng(20261227).choice(times, (1000, len(times)))
    row["median_ms_ci"] = np.quantile(np.median(draw, axis=1), [.025, .975]).tolist()
    if scores is not None:
        row.update(analysis(scores, labels))
        row.update(intervals(scores, labels))
    destination = args.out / f"{method}-{shots}-{seed}-{args.device}.json"
    temporary = destination.with_suffix(".tmp")
    temporary.write_text(json.dumps(row, indent=2) + "\n", encoding="utf-8")
    temporary.replace(destination)
    print("CHECKPOINT", destination.name, row["median_ms"], row.get("auroc"), flush=True)


def run_visurex(args, size, model, requests):
    splits = data.load_splits(str(args.data), "screw", 256 if size == 224 else 512, size)
    pool = [row[2] for row in splits["train"].data_to_iterate]
    rows = splits["test"].data_to_iterate
    labels = np.array([row[1] != "good" for row in rows])
    transform = splits["test"].transform_img
    selections = {k: [list(data.select_shots(len(pool), k, seed)) for seed in range(3)]
                  for k, _ in requests}
    timing_indices = choices(rows)
    chosen = range(len(rows)) if args.device == "cuda" else timing_indices
    backbone = DinoV2Backbone(model, size, device=torch.device(args.device))
    for _ in range(3):
        prepare(backbone, transform, rows[0][2], False)
    test, extraction = {}, {}
    for i in chosen:
        start = time.perf_counter()
        test[i] = prepare(backbone, transform, rows[i][2], False)
        extraction[i] = time.perf_counter() - start
    cache = {}
    for k, rotation in requests:
        prefix = "ViT-B/14" if "base" in model else "ViT-S/14"
        method = f"{prefix.replace('/', '-')}-{size}" + ("-rotation" if rotation else "")
        for seed, indices in enumerate(selections[k]):
            target = args.out / f"{method}-{k}-{seed}-{args.device}.json"
            if target.exists():
                continue
            refs = [pool[i] for i in indices]
            for path in refs:
                if (path, rotation) not in cache:
                    cache[path, rotation] = prepare(backbone, transform, path, rotation)
            bank = np.concatenate([cache[path, rotation] for path in refs])
            detector = KShotPatchNN(DetectorConfig(metric="cosine", aggregation="mean_top",
                                                     top_fraction=.01), num_workers=4,
                                    device=torch.device(args.device))
            detector.fit(bank, backbone.grid)
            detector.predict(test[timing_indices[0]])
            scores, times = [], []
            for i in chosen:
                start = time.perf_counter()
                score, _ = detector.predict(test[i])
                if i in timing_indices:
                    times.append(1000 * (extraction[i] + time.perf_counter() - start))
                scores.append(score.item())
            record(args, method, k, seed, refs, np.asarray(scores) if args.device == "cuda" else None,
                   labels, times)


def run_official(args):
    from src import detection
    from src.backbones import get_model
    from src.utils import get_dataset_info, limit_cpu_threads, list_images

    # Same official Torch Hub model and weights, loaded from a pinned local clone.
    hub_load = torch.hub.load
    def local_hub(repo, model, *positional, **keywords):
        if repo != "facebookresearch/dinov2":
            raise ValueError(repo)
        return hub_load(str(ROOT / "artifacts/dinov2-official-probe"), model,
                        *positional, source="local", **keywords)
    torch.hub.load = local_hub
    limit_cpu_threads(4)
    _, anomalies, mask, rotation = get_dataset_info("MVTec", "agnostic")
    model = get_model("dinov2_vits14", args.device, smaller_edge_size=448)
    folder = args.data / "screw/train/good"
    names = list_images(folder)
    assert 48 <= int(len(names) * .8)
    test_root = args.data / "screw/test"
    test_types = sorted(["good", *anomalies["screw"]])
    test_rows = [(None, kind, filename) for kind in test_types
                 for filename in list_images(test_root / kind)]
    timing_files = {f"{test_rows[i][1]}/{test_rows[i][2]}" for i in choices(test_rows)}

    def timing_images(folder):
        filenames = list_images(folder)
        directory = Path(folder)
        if directory.parent == test_root:
            return [name for name in filenames if f"{directory.name}/{name}" in timing_files]
        return filenames

    if args.device == "cpu":
        detection.list_images = timing_images
    import cv2
    sample = cv2.cvtColor(cv2.imread(str(folder / names[0])), cv2.COLOR_BGR2RGB)
    for _ in range(3):
        image, _ = model.prepare_image(sample)
        model.extract_features(image)
    reference_cache = {}
    original_extract = model.extract_features
    # CPU latency measures inference after bank setup. Build immutable
    # reference tokens on the GTX 1650 outside the timer, as in the CUDA run.
    reference_model = (get_model("dinov2_vits14", "cuda", smaller_edge_size=448)
                       if args.device == "cpu" else model)

    def cached_cpu_references(reference_names):
        # The official detector visits each reference's eight views before any
        # test image. Cache just that setup phase. Test features remain timed.
        keys = iter((name, angle) for name in reference_names for angle in range(8))

        def extract(image):
            key = next(keys, None)
            if key is None:
                return original_extract(image)
            if key not in reference_cache:
                reference_cache[key] = reference_model.extract_features(image)
            # FAISS normalizes arrays in place after bank construction.
            return reference_cache[key].copy()

        return extract

    np.random.seed(0)
    for shots in (8, 16):
        for seed in range(3):
            if (args.out / f"AnomalyDINO-{shots}-{seed}-{args.device}.json").exists():
                continue
            np.random.seed(seed)
            references = names[seed * shots:(seed + 1) * shots]
            if args.device == "cpu":
                model.extract_features = cached_cpu_references(references)
            scores, _, times = detection.run_anomaly_detection(
                model, "screw", str(args.data), shots, anomalies, str(args.out),
                masking=mask["screw"], rotation=rotation["screw"],
                faiss_on_cpu=True, seed=seed, save_patch_dists=False,
            )
            labels = np.array([not name.startswith("good/") for name in scores])
            record(args, "AnomalyDINO", shots, seed, references,
                   np.asarray(list(scores.values())) if args.device == "cuda" else None,
                   labels, np.array([times[name] for name in sorted(timing_files)]) * 1000)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--device", choices=("cpu", "cuda"), required=True)
    parser.add_argument("--method", choices=("base224", "small224", "small448", "official"), required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--data", type=Path, default=Path("data/raw/mvtec_ad"))
    args = parser.parse_args()
    args.command = subprocess.list2cmdline(sys.argv)
    args.execution_commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    args.out.mkdir(parents=True, exist_ok=True)
    args.data = args.data.resolve()
    sys.path.insert(0, str(ROOT / "artifacts/anomalydino-probe"))
    torch.set_num_threads(4)
    torch.manual_seed(0)
    print("START", args.method, args.device, torch.__version__, flush=True)
    if args.method == "official":
        run_official(args)
    elif args.method == "base224":
        run_visurex(args, 224, "vit_base_patch14_dinov2.lvd142m", [(8, False), (16, False)])
    elif args.method == "small224":
        run_visurex(args, 224, "vit_small_patch14_dinov2.lvd142m", [(8, False)])
    else:
        run_visurex(args, 448, "vit_small_patch14_dinov2.lvd142m",
                    [(8, False), (16, False), (8, True), (16, True)])


if __name__ == "__main__":
    main()
