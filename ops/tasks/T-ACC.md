# T-ACC (OWNER GO 01:20 IST Dec 28): raise accuracy, honestly. Read ops/ACCURACY_PLAN.md first.
Branch: exp/2026-12-28-accuracy (from main research code). Results to experiments/2026-12-28-accuracy/. GPU: GTX 1650.
Phase A (tuning, VisA ONLY; never score MVTec/KSDD2 defects during tuning):
 A1 Reproduce AnomalyDINO-S exactly (ViT-S/14 448px, cosine 1-NN, top-1% mean, Gaussian sigma 4, PCA foreground mask for object classes, rotation-augmented refs) at k=8 and k=16. Sanity target: VisA ~92.6 (k8)/93.8 (k16) per WACV'25 paper. Report gap if not reached and why.
 A2 ViT-B/14 448 fp16, multi-layer features (mid+last), rotation step 30/45. Log VRAM and p50/p95 latency per image.
 A3 672px or 2x2 tiles for small-defect classes (macaroni2, pcb*, capsules) only if A2 leaves them <0.95.
 A4 Threshold rule from normals only: 96th percentile of scores on held-out NORMAL images per category (never defects).
 Freeze: write CONFIG.json + sha256, commit BEFORE any Phase B scoring.
Phase B (one run each, frozen config): MVTec AD test (label as DEVELOPMENT, already seen), KSDD2 test (development), and MVTec AD 2: download test_public (free links; check Vial/Wallplugs links), score once; prepare a private-test submission but DO NOT submit until owner approves.
Report per category: image AUROC, recall at the frozen threshold, FA rate, Clopper-Pearson 95% CIs, recall at <=5% FA. Every config tried listed. Screw shown even if worse.
Phase C (only if screw or macaroni2 recall <90% at <=5% FA after B): Dinomaly2 8/16-shot, trained on a cloud GPU only if possible; otherwise report blocked.
Comment "[codex] T-ACC <phase> DONE <commit>" after each phase. Do not change the site; Claude integrates.
