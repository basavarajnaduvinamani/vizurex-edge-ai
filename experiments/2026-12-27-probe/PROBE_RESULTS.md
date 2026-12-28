# MVTec AD screw exploratory probe

Reported 2026-12-26 India Standard Time. Completed scoring for 27/27 configurations and CPU timing for 27/27. Missing measurements are marked NOT RUN.

| Method | k | Seed | Image AUROC | Recall @ ≤1% FA | Recall @ ≤5% FA | GPU ms/img | CPU ms/img |
|---|---:|---:|---:|---:|---:|---:|---:|
| ViT-S-14-224 | 8 | 0 | 0.8317 | 0.1345 | 0.5714 | 35.13 | 124.70 |
| ViT-S-14-224 | 8 | 1 | 0.8336 | 0.1345 | 0.3782 | 36.88 | 123.85 |
| ViT-S-14-224 | 8 | 2 | 0.8237 | 0.1513 | 0.3697 | 35.51 | 127.98 |
| ViT-B-14-224 | 8 | 0 | 0.8080 | 0.2773 | 0.4202 | 76.50 | 431.20 |
| ViT-B-14-224 | 8 | 1 | 0.8176 | 0.2857 | 0.4622 | 75.16 | 432.65 |
| ViT-B-14-224 | 8 | 2 | 0.8596 | 0.3109 | 0.3529 | 75.11 | 431.17 |
| ViT-B-14-224 | 16 | 0 | 0.8944 | 0.3782 | 0.5378 | 75.28 | 439.99 |
| ViT-B-14-224 | 16 | 1 | 0.9061 | 0.3193 | 0.5210 | 75.83 | 439.54 |
| ViT-B-14-224 | 16 | 2 | 0.8284 | 0.4286 | 0.4958 | 76.57 | 438.37 |
| ViT-S-14-448 | 8 | 0 | 0.8578 | 0.4034 | 0.5126 | 89.27 | 550.42 |
| ViT-S-14-448 | 8 | 1 | 0.8916 | 0.4790 | 0.6387 | 88.40 | 548.28 |
| ViT-S-14-448 | 8 | 2 | 0.8586 | 0.2437 | 0.2521 | 87.92 | 551.86 |
| ViT-S-14-448 | 16 | 0 | 0.9436 | 0.6555 | 0.8067 | 95.16 | 599.16 |
| ViT-S-14-448 | 16 | 1 | 0.9481 | 0.5378 | 0.7983 | 94.73 | 599.93 |
| ViT-S-14-448 | 16 | 2 | 0.9195 | 0.2269 | 0.7227 | 95.17 | 607.36 |
| ViT-S-14-448-rotation | 8 | 0 | 0.9379 | 0.5546 | 0.6218 | 138.05 | 819.70 |
| ViT-S-14-448-rotation | 8 | 1 | 0.8998 | 0.4790 | 0.5378 | 138.11 | 796.74 |
| ViT-S-14-448-rotation | 8 | 2 | 0.9221 | 0.4286 | 0.6387 | 138.32 | 872.70 |
| ViT-S-14-448-rotation | 16 | 0 | 0.9486 | 0.6218 | 0.7479 | 195.09 | 1070.79 |
| ViT-S-14-448-rotation | 16 | 1 | 0.9436 | 0.7395 | 0.7731 | 195.13 | 1078.83 |
| ViT-S-14-448-rotation | 16 | 2 | 0.9377 | 0.4034 | 0.7899 | 195.08 | 1063.09 |
| AnomalyDINO | 8 | 0 | 0.9195 | 0.2941 | 0.7059 | 279.50 | 702.87 |
| AnomalyDINO | 8 | 1 | 0.8975 | 0.2269 | 0.6555 | 408.12 | 699.26 |
| AnomalyDINO | 8 | 2 | 0.9035 | 0.1933 | 0.7395 | 342.32 | 729.80 |
| AnomalyDINO | 16 | 0 | 0.9141 | 0.2101 | 0.6975 | 488.66 | 886.62 |
| AnomalyDINO | 16 | 1 | 0.9088 | 0.1681 | 0.6891 | 462.16 | 797.92 |
| AnomalyDINO | 16 | 2 | 0.9383 | 0.6387 | 0.7899 | 454.98 | 759.74 |

## Protocol and limits

- The VisureX runs use the [S2](../../docs/FEWSHOT_PROTOCOL_v2.md) sorted 80/20 normal split and its seeded reference sampler. Only the reference pool contributes to the 1-NN bank. The official test set is unchanged.
- VisureX uses unmasked last-layer patch embeddings, cosine distance to one nearest patch, and the mean of the largest ceil(1% × patch count) distances. The 224 px runs resize the shorter edge to 256 before centre cropping. The 448 px runs resize to 512 before centre cropping. The rotation conditions apply the official AnomalyDINO eight-angle image transform to references only.
- Official AnomalyDINO uses its default ViT-S/14, shorter edge 448 px, agnostic screw preprocessing (reference rotations and test-image PCA masking), and consecutive sorted reference samples for each seed, all within the S2 reference pool. Its top-1% rule uses floor with a minimum of one patch. This comparison changes several factors at once. The rotation pairs within VisureX isolate reference rotation.
- The operating points are **post-hoc**. Each threshold is the good-test score that permits at most floor(target rate × good-test count) false alarms under a strict greater-than rule. Test set per configuration: 41 good and 119 defective. The CSV records achieved rates and thresholds. These are test-set operating points.
- Per-row 95% percentile intervals in the CSV use 1,000 stratified bootstrap draws for test scores, with thresholds recomputed on each draw, and 1,000 sample draws for median latency. The same test images are reused across seeds, and intervals are conditional on each reference bank.
- VisureX latency combines per-image decode, transform and embedding time with per-image search and score time for the first 10 good and first 10 defective test files in dataset order. Features are reused across seeds. The official path times the same sample using its native timer (decode through search and mask, before score aggregation). Its CUDA run scores all test images, and its CPU run uses only the timing sample, with its reference bank prepared on the GTX 1650 and cached outside the timer. The CPU run extracts and searches query features on the CPU. Official GPU timing uses GPU embeddings and CPU FAISS because this Windows environment has CPU FAISS. VisureX runs both embedding and search on the listed device.

## Reproduction

- GPU: NVIDIA GeForce GTX 1650 (4 GB), driver 610.91. CPU: Intel Core i5-12450H. PyTorch 2.7.0+cu126, OpenCV 4.11.0, FAISS CPU 1.15.1, tifffile 2025.5.10, four CPU threads. Each backbone received three warm-up forwards.
- [Official AnomalyDINO](https://github.com/dammsi/AnomalyDINO/tree/dd35b0f1f6ff6146d196fe4efd3457a58ebcb1e0). [Official DINOv2 loader](https://github.com/facebookresearch/dinov2/tree/7764ea0f912e53c92e82eb78a2a1631e92725fc8).
- VisureX weights are the timm ViT-S/14 and ViT-B/14 LVD-142M checkpoints. The official baseline uses Facebook Research's ViT-S/14 checkpoint. No images or model weights are tracked here.
- Run from the repo root with the existing few-shot Python environment. Set HF_HOME to the cached timm models and TORCH_HOME to the cache containing the official ViT-S/14 checkpoint. The external clone paths used by the runner are artifacts/anomalydino-probe and artifacts/dinov2-official-probe.
- The CSV lists the timing and scoring command, seed and Git commit per configuration. Commands below use the same few-shot environment.

- `103fee67ba1e66f101db1bc46f68695c52b31951` — `python -B experiments/2026-12-27-probe/run.py --method official --device cuda --out artifacts/probe-run/rows`
- `2b21bc032ac0cbbfeee474b8c90c2d2c034c5e70` — `python -B experiments/2026-12-27-probe/run.py --method base224 --device cpu --out artifacts/probe-run/rows`
- `2b21bc032ac0cbbfeee474b8c90c2d2c034c5e70` — `python -B experiments/2026-12-27-probe/run.py --method base224 --device cuda --out artifacts/probe-run/rows`
- `2b21bc032ac0cbbfeee474b8c90c2d2c034c5e70` — `python -B experiments/2026-12-27-probe/run.py --method small224 --device cpu --out artifacts/probe-run/rows`
- `2b21bc032ac0cbbfeee474b8c90c2d2c034c5e70` — `python -B experiments/2026-12-27-probe/run.py --method small224 --device cuda --out artifacts/probe-run/rows`
- `2b21bc032ac0cbbfeee474b8c90c2d2c034c5e70` — `python -B experiments/2026-12-27-probe/run.py --method small448 --device cpu --out artifacts/probe-run/rows`
- `2b21bc032ac0cbbfeee474b8c90c2d2c034c5e70` — `python -B experiments/2026-12-27-probe/run.py --method small448 --device cuda --out artifacts/probe-run/rows`
- `f45652ed139883a6a1e2b385b98bcce817b0951b` — `python -B experiments/2026-12-27-probe/run.py --method official --device cpu --out artifacts/probe-run/rows`
