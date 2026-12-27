# PREREG draft: MVTec AD screw confirmatory run (Dec 26 2026)
Status: **draft, not committed.** Becomes `PREREG.md` in the repo; its commit hash is logged in DECISIONS.md before any confirmatory run and before `experiments/2026-12-27-probe/PROBE_RESULTS.md` is read. Targets come from the v6 bar (PROCESS_PLAN Phase 2), not from the probe.

## 1. Exploratory vs confirmatory
- **Exploratory (may inform, never set targets):** the 1E probe (`research/CODEX_PROBE_1E.md`): its thresholds come from good *test* images (post-hoc), it compares many configs on the same test set, so its numbers are labelled "exploratory, post-hoc threshold" everywhere. Earlier S2 screw results (0.83 / 0.63 at k=8, docs/sprint/S2_RESULTS) are also already seen.
- **Confirmatory:** only the run below, with config, threshold rule and pass criteria fixed here. MVTec screw has one public test set; the probe will see it. The run counts as confirmatory **only if this file is committed before probe results are read**. If not, the same run is reported as exploratory and no pass/fail is claimed.
- **Real-screw 1E set:** descriptive only (n pieces, n defective, lighting); no recall or CI below 30 defective (PROCESS 1E). No pass/fail.
- January partner-plant piece/lot-level pre-registration is separate.

## 2. Data (primary source)
MVTec AD screw, official split: train 320 good; test 41 good + 119 defective, 5 defect groups (Bergmann et al., CVPR 2019, Table 1: https://openaccess.thecvf.com/content_CVPR_2019/papers/Bergmann_MVTec_AD_--_A_Comprehensive_Real-World_Dataset_for_Unsupervised_Anomaly_CVPR_2019_paper.pdf). Licence CC BY-NC-SA 4.0, research/demo only (1D-03). One image = one piece (1D-28). The run asserts these counts from disk and stops if they differ.

## 3. Methods (frozen)
- **Primary:** DINOv2 ViT-S/14 kNN (1-NN patch distance, mean of top 1% patches, as 1A-07), 448 px, reference images rotation-augmented as in AnomalyDINO (1A-05; rotation setting copied from the official repo, commit recorded here before the run), **k = 8**, seeds 0, 1, 2.
- **Secondary:** same at k = 16.
- **Comparator:** current L0, DINOv2 ViT-S/14 kNN, 224 centre crop, no rotation, k = 8, seeds 0, 1, 2, under the threshold rule below.
- If 448 px + rotated bank does not fit in 4 GB GPU memory, the identical config runs on CPU. No config change after this file is committed.

## 4. Splits and threshold
- References: k train-good images drawn with the seed. Calibration: the remaining 320 - k train-good images (312 at k=8, 304 at k=16), disjoint from references and test. Test: official set, touched once.
- Threshold (conformal rank rule, 1F-12): tau = the ceil((n+1)(1-alpha))-th smallest calibration score. **alpha = 3%** for the 5% bar (n=312: 304th, 8 above); **alpha = 1%** for the stretch (n=312: 310th, 2 above). Flag if score > tau.
- Any threshold chosen on test is reported only as "oracle, not deployable" (1F-07).

## 5. Targets (v6 bar; arithmetic = exact binomial, Inferred)
| Item | Rule | Screw counts |
|---|---|---|
| **Pass (primary)** | recall at tau(3%) >= 0.90 AND one-sided 95% Clopper-Pearson LB >= 0.80 AND observed test FA <= 5% (PROCESS Ph2) | >= 108/119 caught (108/119 = 0.908, LB 0.852) AND <= 2/41 good flagged |
| Seeds | primary result = median-recall seed; pass needs >= 2 of 3 seeds to pass; all seeds published | |
| Stretch | recall at tau(1%) >= 0.80 | descriptive only: 41 good cannot resolve 1% (one FA = 2.4%) |
| Secondary | image AUROC >= 0.90, 1000x bootstrap CI (good/defect resampled separately) | |
- **FA reporting:** observed x/41 with one-sided 95% CP upper bound (0/41 -> 7.0%, 1/41 -> 11.1%, 2/41 -> 14.6%). **No claim of "FA <= 5% proven"** is possible on this set; that needs >= 59 good with 0 flagged (1C-19).
- Pass odds (for reading the result): with true recall 0.90 the recall rule passes 47% of the time, at 0.95 98%; with true FA 3% the <= 2/41 rule passes 88%, at 5% 66%.
- **What Dec 28 can claim if it passes:** "On MVTec AD screw (non-commercial benchmark), pre-registered recall X/119 (LB Y) at a threshold set on training-good images; false alarms Z/41 (upper bound W)." **Cannot claim:** a proven <= 5% false-alarm rate, anything at 1%, anything about real partner-plant parts or latency.
- A miss is reported as a miss; the bar is not lowered (PROCESS Ph2).

## 6. Outputs
Per-seed CSV of scores, tau, recall, FA, bounds, AUROC; command, commit, seed and dataset hash for every number; deviations from this file listed at the top of the results.
