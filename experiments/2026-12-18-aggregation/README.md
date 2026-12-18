# Image-score aggregation fairness check

Post-hoc exploratory ablation on the previously inspected MVTec AD benchmark.
This is not a new detection method or a new preregistered confirmation study.

Frozen before execution: k=8; seeds 0,1,2; all 15 categories; resize 256 and
centre crop 224; original CPU backbones, checkpoint hashes, four threads,
reference filenames, last-20%-of-sorted-train/good calibration split and p99
normal-only threshold policy. No coreset or foreground mask at k=8.

Only scientific change: PatchCore squared-L2 image aggregation changes from
max to mean_top; DINOv2 cosine aggregation changes from mean_top to max.
`T = max(1, ceil(0.01 * patch_count))`. Each changed score gets its own p99
threshold fitted to the same calibration images, never to test images.

Exact commands from the development root (existing environment; no installs):

```powershell
.\.venv-fewshot\Scripts\python.exe -B experiments/2026-12-18-aggregation/run.py --phase smoke
.\.venv-fewshot\Scripts\python.exe -B experiments/2026-12-18-aggregation/run.py --phase full
```

The smoke gate covers ten test images for each backbone before the full run.
The full run reproduces both old rules alongside both new rules. Original
scores must agree within absolute 5e-6; decisions must agree exactly and image
AUROC/recall/false-alarm rate must match within 1e-12, otherwise execution stops.

Implementation-only savings: extract only the union of the saved references,
cache features once per category/backbone, reuse each patch-distance vector for
both image aggregations, and omit anomaly-map computation (not used by these
image metrics). Original dataset transforms, checkpoint and batch size remain.

Private caches and per-seed score/calibration evidence go only into the fresh
ignored `artifacts/2026-12-18-aggregation/` folder. Checkpoints are exclusive
new-file writes and support resume; existing experiment results are never
overwritten. Model checkpoints and the original source/result sidecars are
hash-checked before and after execution. No raw images or weights are committed.

Final `results.csv` contains category means and macro means; `per_seed.csv`
contains all original/new seed results; `macro.json` records seed macros and
category-bootstrap AUROC intervals. `run_metadata.json` records runtime,
environment, available GPU (not used), provenance hashes and protocol deviations.
CPU runtime is not a GPU inference measurement.

## Completed results

All 90 changed configurations completed (two backbones, 15 categories, three
seeds). All 90 original controls reproduced with **zero** test-score and
calibration-score differences and identical decisions. Hashes of 207 original
source/result/checkpoint files remained unchanged. `verification.json` records
the final independent table, threshold and confusion-count checks; run it with:

```powershell
.\.venv-fewshot\Scripts\python.exe -B experiments/2026-12-18-aggregation/verify.py
```

That verification command writes a fresh verification.json and refuses to
overwrite an existing one. The experiment runner likewise preserves completed
checkpoints and refuses to overwrite final result tables.

Hardware: the available GPU was NVIDIA GeForce GTX 1650, **not used**. Inference
and nearest-neighbour scoring stayed on CPU, four Torch threads, to preserve
the original protocol. Full experiment-loop runtime was 1104.0014042999828 s;
the separate 10-image-by-two-backbone smoke gate took 43.98165000000154 s.
These runtimes include extraction/scoring/checkpoint work, not just inference;
the full timer excludes imports/initial provenance setup and final reporting.
Environment and UTC timestamps are in run_metadata.json.

| Variant | Macro image AUROC | Macro recall | Macro false-alarm rate |
|---|---:|---:|---:|
| PatchCore max (existing) | 0.924182 | 0.713985 | 0.081065 |
| PatchCore top-1% (new) | 0.925405 | 0.731629 | 0.107557 |
| DINOv2 top-1% (existing) | 0.955955 | 0.806550 | 0.053439 |
| DINOv2 max (new) | 0.947739 | 0.754995 | 0.047996 |

Table display is rounded; results.csv retains full precision. Macro means are
unweighted over the 15 category means, each averaged over seeds 0,1,2. DINOv2
has the higher descriptive macro AUROC in both matched-aggregation comparisons;
this is not a claim of statistical significance or industrial reliability.
The additional category-bootstrap intervals in macro.json use 10,000 replicates
and RNG seed 20261218 (not the original breadth report's bootstrap RNG seed).
They describe variation across these fixed benchmark categories, not new users
or independent industrial trials. No new real-capture evaluation is claimed.
