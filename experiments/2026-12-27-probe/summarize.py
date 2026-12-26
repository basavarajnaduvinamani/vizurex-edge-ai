"""Assemble the screw probe report from completed device checkpoints."""
import argparse
import csv
from datetime import datetime
import json
from pathlib import Path

EXPERIMENT = Path(__file__).resolve().parent
EXPECTED = (
    ("ViT-S-14-224", (8,)),
    ("ViT-B-14-224", (8, 16)),
    ("ViT-S-14-448", (8, 16)),
    ("ViT-S-14-448-rotation", (8, 16)),
    ("AnomalyDINO", (8, 16)),
)


def format_value(row, key, digits=4):
    value = row.get(key)
    return f"{value:.{digits}f}" if value is not None else "NOT RUN"


def load_rows(source):
    indexed = {}
    for file in source.glob("*.json"):
        row = json.loads(file.read_text(encoding="utf-8"))
        key = (row["method"], row["k"], row["seed"], row["device"])
        if key in indexed:
            raise ValueError(f"Duplicate checkpoint: {key}")
        indexed[key] = row
    for method, counts in EXPECTED:
        for k in counts:
            for seed in range(3):
                gpu = indexed.get((method, k, seed, "cuda"), {})
                cpu = indexed.get((method, k, seed, "cpu"), {})
                if gpu and cpu and gpu["references"] != cpu["references"]:
                    raise ValueError(f"CPU/GPU reference mismatch in {method}, {k}, {seed}")
                result = {"method": method, "k": k, "seed": seed}
                for key in ("auroc", "auroc_ci", "recall_1", "recall_1_ci", "recall_5", "recall_5_ci",
                            "tau_1", "tau_5", "fa_1", "fa_5", "n_good", "n_defect"):
                    result[key] = gpu.get(key)
                result["references"] = (gpu or cpu).get("references")
                for device, row in (("gpu", gpu), ("cpu", cpu)):
                    for key in ("median_ms", "median_ms_ci", "timing_n", "command", "execution_commit"):
                        result[f"{device}_{key}"] = row.get(key)
                yield result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("checkpoints", type=Path)
    args = parser.parse_args()
    rows = list(load_rows(args.checkpoints))
    results_table = [
        "| Method | k | Seed | Image AUROC | Recall @ ≤1% FA | Recall @ ≤5% FA | GPU ms/img | CPU ms/img |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        values = [format_value(row, k) for k in ("auroc", "recall_1", "recall_5")]
        latencies = [format_value(row, f"{device}_median_ms", 2) for device in ("gpu", "cpu")]
        results_table.append("| " + " | ".join(
            [row["method"], str(row["k"]), str(row["seed"]), *values, *latencies]
        ) + " |")
    with (EXPERIMENT / "per_seed.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({key: json.dumps(value) if isinstance(value, list) else
                             value if value is not None else "NOT RUN" for key, value in row.items()})

    commands = sorted({(row[f"{run}_execution_commit"], row[f"{run}_command"])
                       for row in rows for run in ("gpu", "cpu") if row[f"{run}_command"]})
    n_scored = sum(row["auroc"] is not None for row in rows)
    n_cpu_timed = sum(row["cpu_median_ms"] is not None for row in rows)
    n_good, n_defect = next(((r["n_good"], r["n_defect"]) for r in rows if r["auroc"] is not None), (None, None))
    report = [
        "# MVTec AD screw exploratory probe", "",
        f"Reported {datetime.now().astimezone():%Y-%m-%d %Z}. "
        f"Completed scoring for {n_scored}/{len(rows)} configurations and CPU timing for "
        f"{n_cpu_timed}/{len(rows)}. Missing measurements are marked NOT RUN.",
        "", *results_table, "", "## Protocol and limits", "",
        "- The VisureX runs use the [S2](../../docs/FEWSHOT_PROTOCOL_v2.md) sorted 80/20 normal split "
        "and its seeded reference sampler. "
        "Only the reference pool contributes to the 1-NN bank. The official test set is unchanged.",
        "- VisureX uses unmasked last-layer patch embeddings, cosine distance to one nearest patch, "
        "and the mean of the largest ceil(1% × patch count) distances. The 224 px runs resize the shorter "
        "edge to 256 before centre cropping. The 448 px runs resize to 512 before centre cropping. "
        "The rotation conditions apply the official AnomalyDINO eight-angle image transform to references only.",
        "- Official AnomalyDINO uses its default ViT-S/14, shorter edge 448 px, agnostic screw "
        "preprocessing (reference rotations and test-image PCA masking), and consecutive sorted "
        "reference samples for each seed, all within the S2 reference pool. Its top-1% rule uses "
        "floor with a minimum of one patch. This comparison "
        "changes several factors at once. The rotation pairs within VisureX isolate reference rotation.",
        "- The operating points are **post-hoc**. Each threshold is the good-test score that permits "
        "at most floor(target rate × good-test count) false alarms under a strict greater-than rule. "
        f"Test set per configuration: {n_good} good and {n_defect} defective. "
        "The CSV records achieved rates and thresholds. These are test-set operating points.",
        "- Per-row 95% percentile intervals in the CSV use 1,000 stratified bootstrap draws for "
        "test scores, with thresholds recomputed on each draw, and 1,000 sample draws for median latency. "
        "The same test images are reused across seeds, and intervals are conditional on each reference bank.",
        "- VisureX latency combines per-image decode, transform and embedding time with per-image "
        "search and score time for the first 10 good and first 10 defective test files in dataset "
        "order. Features are reused across "
        "seeds. The official path times the same sample using its native timer (decode through search "
        "and mask, before score aggregation). Its CUDA run scores all test images, and its CPU run "
        "uses only the timing sample, with its reference bank prepared on the GTX 1650 and cached "
        "outside the timer. The CPU run extracts and searches query features on the CPU. "
        "Official GPU timing uses GPU embeddings and CPU FAISS because "
        "this Windows environment has CPU FAISS. VisureX runs both embedding and search on the listed device.",
        "", "## Reproduction", "",
        "- GPU: NVIDIA GeForce GTX 1650 (4 GB), driver 610.91. CPU: Intel Core i5-12450H. "
        "PyTorch 2.7.0+cu126, OpenCV 4.11.0, FAISS CPU 1.15.1, tifffile 2025.5.10, "
        "four CPU threads. Each backbone received three warm-up forwards.",
        "- [Official AnomalyDINO](https://github.com/dammsi/AnomalyDINO/tree/dd35b0f1f6ff6146d196fe4efd3457a58ebcb1e0). "
        "[Official DINOv2 loader](https://github.com/facebookresearch/dinov2/tree/7764ea0f912e53c92e82eb78a2a1631e92725fc8).",
        "- VisureX weights are the timm ViT-S/14 and ViT-B/14 LVD-142M checkpoints. The official "
        "baseline uses Facebook Research's ViT-S/14 checkpoint. No images or model weights are tracked here.",
        "- Run from the repo root with the existing few-shot Python environment. Set HF_HOME to "
        "the cached timm models and TORCH_HOME to the cache containing the official ViT-S/14 checkpoint. "
        "The external clone paths used by the runner are artifacts/anomalydino-probe and "
        "artifacts/dinov2-official-probe.",
        "- The CSV lists the timing and scoring command, seed and Git commit per configuration. "
        "Commands below use the same few-shot environment.",
        "",
    ]
    report.extend(f"- `{commit}` — `python -B {command}`" for commit, command in commands)
    (EXPERIMENT / "PROBE_RESULTS.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"Reported {n_scored}/{len(rows)} scoring rows; {n_cpu_timed} CPU timing rows.")


if __name__ == "__main__":
    main()
