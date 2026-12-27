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
