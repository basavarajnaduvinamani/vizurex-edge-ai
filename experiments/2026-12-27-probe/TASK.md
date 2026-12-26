# Codex task 1E: exploratory model probe (30 min, on the owner's laptop)

Repo: vizurex-edge-ai. Branch: exp/2026-12-27-probe (from main). Commit as the owner, no co-author lines.

1. On MVTec AD screw (same split as docs/sprint/S2_RESULTS), run:
   - DINOv2 ViT-B/14 kNN (1-NN, top-1% mean patch score), k = 8 and k = 16 reference images, seeds 0,1,2, 224 centre crop.
   - AnomalyDINO (official repo, its default settings for screw), k = 8 and k = 16, seeds 0,1,2.
   - Re-run our current DINOv2 ViT-S/14 k=8 for a same-machine baseline.
   - DINOv2 ViT-S/14 k=8 and k=16 with rotation-augmented reference images (as in AnomalyDINO) at 448 px, with and without rotation, to isolate what closes the screw gap.
2. Report image AUROC, and recall at 1% and 5% false-alarm rate (threshold from good test images; label this post-hoc), plus GPU (GTX 1650) and CPU ms per image.
3. Write experiments/2026-12-27-probe/PROBE_RESULTS.md: a table with method, k, seed, AUROC, recall@1%FA, recall@5%FA, ms/img, plus the exact command, commit hash and seed for every number. Also commit the per-seed CSV.
4. This is exploratory: do not tune on the test set beyond what is listed. Do not change app code.
5. Push the branch and paste the PROBE_RESULTS.md table back.
