# Codex task: accuracy push (about 2 h, owner's laptop, GTX 1650)

Branch: exp/2026-12-27-push (already has the probe and experiments/2026-12-27-probe/PREREG.md). Commit as the owner, no co-author lines. Push after each part.

## Part 1: the locked confirmatory run (do this first, exactly as written)
Run experiments/2026-12-27-probe/PREREG.md section 3-5 exactly: primary (448 px, rotation-augmented bank, k=8, seeds 0,1,2), secondary (k=16), comparator (224, k=8). Threshold = conformal rank rule on calibration train-good (alpha 3% and 1%). Report pass/fail per PREREG section 5, even if it fails. Write experiments/2026-12-27-push/CONFIRMATORY.md + csv. Do not change anything in the config.

## Part 2: model search on a DEV set only (never touch screw test images in Part 2)
Dev set (build once, save file lists + seed):
- Good: hold out a random 20% of screw train-good (seed 0) as dev-good; the rest is the reference/memory pool.
- Defects: synthetic defects on dev-good copies (CutPaste-style patches and thin scratch lines on the thread, seeded), plus the real test defects of MVTec metal_nut and grid as cross-category sanity (report separately).
Candidates (each: dev AUROC, dev pAUC up to 5% FPR, recall at 5% FPR, GPU ms/img median of 20, peak GPU MB):
1. ViT-S/14 448, k=16, no rotation (current default).
2. PatchCore WRN50 (layers 2+3), full pool, 10% coreset, at 320 and 512 px.
3. ViT-S/14 448, whole pool as memory (k = all), coreset 10% if memory needs.
4. ViT-S/14 448 multi-layer features (blocks 8 + 12 concatenated), k=16 and full pool.
5. Foreground mask (PCA on patch features, as AnomalyDINO preprocessing) added to the best of 1-4.
6. Native-resolution tiling: 2x2 tiles of 448 from the full image, max over tiles, on the best of 1-4.
7. Rank-average ensemble of the best PatchCore and best DINOv2 config.
If a config exceeds 4 GB GPU memory, run it on CPU and say so. Do not use screw test images anywhere in Part 2.
Select the winner by dev pAUC with a 1000x paired bootstrap vs candidate 1; report the CI of the difference.
Write experiments/2026-12-27-push/DEV_RESULTS.md + csv (command, commit, seed for every number).

## Part 3: stop and report
Do NOT run the winner on the screw test set. Paste the DEV_RESULTS table and the CONFIRMATORY result back to the owner. Claude will write PREREG v2 for the winner before the single test run.
