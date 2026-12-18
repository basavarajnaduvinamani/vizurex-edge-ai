# Aggregation check — 18 December 2026

| Measured fact | Number | Source |
|---|---|---|
| Benchmark coverage | 15 categories, k=8, seeds 0/1/2 | per_seed.csv |
| New aggregation configurations | 90 | verification.json |
| Original controls reproduced | 90; maximum test/calibration score difference 0 | verification.json |
| Preserved original files | 207 hashes | run_metadata.json |
| PatchCore max macro AUROC | 0.924182 (display rounded); category-bootstrap CI in macro.json | results.csv; macro.json |
| PatchCore top-1% macro AUROC | 0.925405 (display rounded); category-bootstrap CI in macro.json | results.csv; macro.json |
| DINOv2 top-1% macro AUROC | 0.955955 (display rounded); category-bootstrap CI in macro.json | results.csv; macro.json |
| DINOv2 max macro AUROC | 0.947739 (display rounded); category-bootstrap CI in macro.json | results.csv; macro.json |

APM: Compared inspection scoring rules under a fixed calibration policy and reported recall/false-alarm trade-offs on 15 benchmark categories.

Pre-doc: Conducted an exploratory matched-aggregation ablation across 15 MVTec AD categories and three seeds; DINOv2 retained the higher descriptive macro AUROC under both scoring rules.

SDE: Built a checkpointed experiment runner with provenance hashes and score/decision checks against 90 original configurations.

Do not say: new anomaly-detection method; GPU-accelerated results; proof of statistical superiority; real screw/glasses qualification; factory adoption; only eight total onboarding images (calibration is additional).

Interview questions:
1. What changed? Only max versus top-1% image aggregation scientifically; checkpoint, transforms, distances, references and calibration policy stayed fixed.
2. Why change the threshold value? A different image score requires recalibration; each rule uses the same normal holdout and p99 policy, never test tuning.
3. What remains uncertain? This is post-hoc analysis on a previously inspected benchmark with three seeds; it does not establish performance on held-out physical captures.
