# Pre-registration: KolektorSDD2 confirmatory check on never-scored defects
Committed before any scoring of these images. Owner approved 22:18 IST, 27 Dec 2026.

## Question
Does the locked VisureX method catch defects it has never been scored on, at the site's bar?

## Data
- Positives: all 246 KolektorSDD2 *defective training* images. Per experiments/2026-12-27-ksdd2/PROTOCOL.md they were excluded from references, calibration and model selection, and no condition has scored them. Codex must first verify (from the saved per-condition files and code) that none of the 246 were ever scored; if any were, STOP and report.
- Negatives: the 894 KolektorSDD2 test normals. These were already scored in the 27 Dec runs; the false-alarm count for this exact model is already known (18/894). The false-alarm half is therefore NOT a fresh test, and the site must say so.

## Locked model (no refit, no tuning)
- Exactly the saved `full` condition, seed 0, from experiments/2026-12-27-ksdd2: same reference pool, same 10% coreset bank, same features (DINOv2 ViT-S/14, settings per PROTOCOL.md), same image score aggregation.
- Threshold: the saved seed-0 full threshold (0.1464163213968277), set on the 417 held-out calibration normals at alpha 0.03. A strict score > threshold flags an image.
- Seed 0 was fixed here before scoring; seeds 1 and 2 are not run.

## Bar (both must hold; one run; no fallback, no re-run)
1. Recall: one-sided 95% Clopper-Pearson lower bound >= 0.70 on 246 defects, i.e. at least 185 of 246 caught.
2. False alarms: one-sided 95% Clopper-Pearson upper bound <= 0.05 on 894 normals, i.e. at most 33 of 894 flagged.

## Reporting (decided now)
- PASS: "Pre-registered check on 246 never-scored KolektorSDD2 defects: X of 246 caught (95% lower bound Y), Z of 894 good flagged. Normal images were seen earlier. Public data, not partner parts."
- MISS: "Pre-registered KolektorSDD2 check missed: X of 246 caught (95% lower bound Y)." Same prominence as a pass. The screw MISS stays on the site either way.
- Also report image-level AUROC on 246 + 894 as secondary (not part of the bar).

## Outputs
experiments/2026-12-28-ksdd2-confirm/: confirm.py, scores.csv (image id, label, score, flagged), result.json (caught, n, recall, lb95, fa, n_good, ub95, pass), CONFIRM.md. Commit SHA of this file is recorded in result.json.
