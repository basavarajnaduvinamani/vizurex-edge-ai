# T-ACC (OWNER GO 01:20 IST Dec 28): raise accuracy, honestly. Read ops/ACCURACY_PLAN.md first.
Branch: exp/2026-12-28-accuracy (from main research code). Results to experiments/2026-12-28-accuracy/. GPU: GTX 1650.
Phase A (tuning, VisA ONLY; never score MVTec/KSDD2 defects during tuning). Split VisA test 50/50 per category (fixed seed, list file committed): tune on half T, report the untouched half H once at freeze. Every k-shot result = mean+-std over 3 reference-sampling seeds.
 A1 Reproduce AnomalyDINO-S exactly (ViT-S/14 448px, cosine 1-NN, top-1% mean, Gaussian sigma 4, PCA foreground mask for object classes, rotation-augmented refs) at k=8 and k=16. Sanity target: VisA ~92.6 (k8)/93.8 (k16) per WACV'25 paper. Report gap if not reached and why.
 A2 ViT-B/14 448 fp16, multi-layer features (mid+last), rotation step 30/45. Log VRAM and p50/p95 latency per image.
 A2b Full-shot arm: all train normals, greedy coreset 10% (PatchCore-style) on best A1/A2 backbone; log VRAM/latency. Product uses whichever wins on T within p95 <=150 ms/img on GTX 1650.
 A3 672px or 2x2 tiles for small-defect classes (macaroni2, pcb*, capsules) only if A2 leaves them <0.95.
 A4 Threshold rule from normals only: 96th percentile of scores on held-out NORMAL images per category (never defects). Held-out normals = train normals NOT used as references (min 20/category; if fewer, say so); test normals are never used for thresholds.
 Freeze: write CONFIG.json + sha256 AND PREDICTIONS.md (expected macro AUROC per dataset, screw/macaroni2 recall, pass/fail rule: recall>=90% at frozen threshold with FA<=5%, CP lower bound reported), commit BEFORE any Phase B scoring. After Phase B, no retuning on MVTec/KSDD2/AD2; any change = new version, new freeze, results labelled v2.
Phase B (one run each, frozen config): MVTec AD test (label as DEVELOPMENT, already seen), KSDD2 test (development), and MVTec AD 2: download test_public (free links; check Vial/Wallplugs links), score once; prepare a private-test submission but DO NOT submit until owner approves.
Report per category: image AUROC, recall at the frozen threshold, FA rate, Clopper-Pearson 95% CIs, recall at <=5% FA (label this ORACLE, test-set-chosen; the frozen threshold is the headline), pixel AUROC + AUPRO on MVTec/AD2, recall per defect type. Pooled product claim only where defects >=300 (else state the CI). Every config tried listed. Screw shown even if worse.
Phase C (cloud spend needs owner OK; only if screw or macaroni2 recall <90% at <=5% FA after B): Dinomaly2 8/16-shot, trained on a cloud GPU only if possible; otherwise report blocked.
Comment "[codex] T-ACC <phase> DONE <commit>" after each phase. Do not change the site; Claude integrates.

## Claude prepared code: branch exp/2026-12-28-accuracy 20f0eb599e023a09ab7bade6e1e3e19dff490281
Verify against AnomalyDINO dd35b0f1f6ff6146d196fe4efd3457a58ebcb1e0, then run per experiments/2026-12-28-accuracy/README.md; fix if wrong.
- `run_phaseA.py` is a standalone runner: torch.hub weights, no faiss. It follows PROTOCOL.md calibration (first 48 reserved, floor 20% of the rest, rng 0). It splits VisA into tune/report halves with `splits/visa_split.json` (seed 20261228). It is resume-safe and writes `results/phaseA.csv`, `results/scores/*.npz` and `results/configs_tried.jsonl`. 10 pytest tests pass.
- It was not run with real weights: the cloud container cannot reach dl.fbaipublicfiles.com or huggingface. A random-weight CPU smoke run on VisA candle (report half, 20 images) ran end to end. No accuracy number comes from that run.
- Still to check on GPU: hub vs official AnomalyDINO scores on 10 images, and the FAISS parity check from PROTOCOL.md.

## EXECUTION ORDER (time-optimised; every bar above unchanged)
Key saving: today `run_phaseA.py` re-extracts test + calibration features and re-runs PCA masks for every (k, seed) row, i.e. 6x per backbone, and re-runs the warm-up per row. Test/cal features and masks do not depend on k or seed. The first 48 sorted normals x all angles cover k8/k16 x seeds 0-2. So extract once, then score every k/seed/rotation/layer combination from RAM.
Timeline from 04:44 IST. Start the MVTec AD 2 download (and the Vial/Wallplugs link check) at 04:44, in parallel, on CPU/network only.
- [ ] 0. Setup, <=25 min: pytest; hub vs official AnomalyDINO on 10 images; FAISS parity on 10 images (faiss-cpu is enough; skip faiss-gpu on Windows, since the torch GPU matmul is the same exact 1-NN). Patch the runner loop to category -> extract once (refs for 48 x union of angles {0,30,45,...}, both blocks 5 and 11 from one forward pass, fp16 on CPU RAM; cal; tune-half test plus masks) -> loop k/seed/rot/layers. Use batched forwards (ViT-S fp32 bs 16, ViT-B fp16 bs 8, which fit in 4 GB) and a DataLoader for decode/rotate. **Gate:** the patched and the original path must give identical scores (max abs diff <1e-5) on candle T, k8, seed0. Otherwise revert to the original loop and say so.
- [ ] A1 ViT-S fp32 rot45, <=15 min: all 6 rows, 3 seeds. **Stop rule:** a macro on T within 1.0 pt of 92.5/93.8 -> A2. Off by more -> one 30-min debug (resize, mask flip, angle set, reference slice), rerun once, then report the gap and its cause. Continue only if the gap is <=3 pt; otherwise stop and post "[codex] T-ACC A1 GAP".
- [ ] A2 ViT-B fp16, <=25 min: one extraction pass gives last and mid+last, at rot 0/45/30. All are scored from the cache, 3 seeds each, all logged. Rot 0 and rot 45 come almost free, because they are subsets of the angles. Run rot30 scoring only if rot45 beats rot0 by >=0.3 pt macro; otherwise log it as pruned.
- [ ] A2b full-shot, <=35 min: best backbone only, 10% coreset on the GPU (`device=cuda`). Timebox overrun -> log it as incomplete and do not use it.
- [ ] A3 672 px, <=30 min, ONLY if a small-defect class is <0.95 on T after A2/A2b. Otherwise log it as skipped (gate passed).
- [ ] A4: free (cal scores already in every row).
- [ ] Freeze, <=15 min: one end-to-end latency pass of the winner on 100 T images through the original uncached path (p50/p95 must be <=150 ms). Then CONFIG.json + sha256 + PREDICTIONS.md: commit and push. Only then score report half H once (test features only, ~2 min).
**Phase A ~1h35 core** (+30 min if the A1 debug runs, +30 min if A3 runs). Before the fix this was ~5-6 h by the README's own per-run figures.
- [ ] Phase B, ~50 min: MVTec -> KSDD2 -> AD2 test_public. AD2 goes last so the download has time to finish; if it has not finished, do the other two first. Each runs once with the frozen config, one extraction pass, 3 seeds from the cache. Compute AUPRO on CPU while the next dataset extracts on the GPU. Prepare the AD2 private submission; do not submit it.
No site deploy/preview during A/B: one push and one "[codex] DONE" comment per phase. Claude integrates once after B.

## LEAN MODE (owner 10:34 IST Dec 28: save Codex tokens, same bar)
- Chain all remaining work into ONE resumable script (finish A3 rows -> select by the existing rule -> freeze CONFIG.json+sha -> PREDICTIONS.md from tune-half means -> commit freeze -> Phase B on VisA report half, MVTec, KSDD2, MVTec AD 2 partial -> results.json + CP bounds). Launch it once in the background, then check only on completion. No polling loops, no re-reading big logs (tail -20 only).
- Heartbeat/status once per 60 min, one line. PR comments only at: freeze committed, Phase B done, blocked. Max 3 lines each.
- Don't re-run tests or guards already green on an unchanged commit. No CI-wait loops.
- Don't paste numbers into chat beyond a 3-line summary; results.json is the source.
- If the limit is near: commit checkpoints first, then a one-line status naming the exact resume command.
- Bars unchanged: tune/report split, freeze before Phase B, 3 seeds, thresholds from normals, CP bounds, every config logged.
RESUME 11:40: run `python experiments\2026-12-28-accuracy\run_all.py --resume --visa-root <VISA> --mvtec-root <MVTEC> --ksdd2-root <KSDD2> --ad2-root <AD2> *>> artifacts\run_all.log` from experiments/2026-12-28-accuracy/run_all.py (Claude, 4219e32); verify --dry-run first; fix if it disagrees with PROTOCOL.

## OWNER DECISION 12:30 IST Dec 28: latency bar raised 150 ms -> 1000 ms p95 per image (uncached, same scope as gates)
Reason: the 150 ms number was a panel guess; the owner's plant target is a verdict in 2-3 s per part. Changed BEFORE freeze; record it in CONFIG.json and PREDICTIONS.md as "latency bar changed by owner before freeze, from 150 to 1000 ms". Re-use the existing gate JSONs (do not re-measure). Then run run_all.py --resume --skip-a3 (no MVTec AD 2): select, freeze, Phase B (VisA report half, MVTec, KSDD2), results JSON. Lean mode. Target done 13:20 IST. Comment "[codex] T-ACC FROZEN <hash>" and "[codex] T-ACC B DONE <hash>".
