# T-EXTRA: CPU latency + few-shot curve (owner GO 2026-12-28 18:25 IST)

HARD STOP 23:00 IST. Whatever is finished at 23:00 is committed and reported; unfinished rows are marked NOT RUN. No reruns, no retuning, no cherry-picking. Lean mode: few tokens, no long logs in comments.

Branch: exp/2026-12-28-accuracy. Frozen config CONFIG.json (e3df2d1) unchanged except the single field named below. Label everything EXPLORATORY (development data; MVTec test images were already scored).

## C (do first, <=45 min): CPU-only latency of Model v2
- Frozen config, res 448, k=16 bank, seed 0, MVTec screw (bank on CPU, CUDA disabled: CUDA_VISIBLE_DEVICES="").
- One image at a time, full scoring (encode + 1-NN + score). 20 warm-up, then 100 timed images from screw/test (sorted order).
- Write results/extra/cpu_latency.json: {hardware (CPU model string), torch_version, threads, n_timed, p50_ms, p95_ms, mean_ms, bar_ms: 1000, config_sha256}.

## D (then, until 23:00): few-shot curve
- Categories (fixed, in this order): mvtec screw, metal_nut, bottle, capsule, carpet.
- k in [8, 4, 1] (in this order), seed 0 only. Only `k` changes; everything else frozen (rot 45, mask auto, pct 96, res 448). Threshold rule unchanged (96th pct of held-out good scores).
- k=16 values come from the existing phaseB results (seed 0), not rerun.
- Write results/extra/fewshot.json: per category per k: image_auroc, caught/n_defect, false_alarms/n_good at the threshold, wall time; plus macro over the 5 per k.
- Commit after each (category,k) row so partial progress survives.

## Report
One PR #11 comment: "[codex] T-EXTRA DONE <sha>" (or "T-EXTRA STOPPED 23:00 <sha>, rows done X/15"). T-PROD stays on HOLD.
