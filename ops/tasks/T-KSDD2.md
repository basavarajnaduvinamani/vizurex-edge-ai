# T-KSDD2: real-production benchmark, KolektorSDD2 (about 45 min, GPU)
Branch: exp/2026-12-27-ksdd2 (from origin/exp/2026-12-27-push). Commit as the owner. Push after each step.
Dataset: KolektorSDD2 (Bozic et al., 2021), https://www.vicos.si/resources/kolektorsdd2/ (download link on that page, go.vicos.si/kolektorsdd2). CC BY-NC-SA 4.0. Record the download URL, file sha256 and image counts (expect 3,335 images: train 2,085 / test 1,004 with 246 / 110 defective; assert from disk and report if different). If the download is blocked, mark BLOCKED with the error.
Protocol (good-only, few-shot, same as our screw method):
1. Models: DINOv2 ViT-S/14 kNN at 448 px (our current default) with k = 8, 16, 64 reference images drawn from TRAIN good (seeds 0,1,2); plus full train-good pool with 10% coreset.
2. Threshold: conformal rank rule alpha 3% on held-out train-good not used as references (as PREREG section 4).
3. Test: the official test split, touched once per config. Report image AUROC (1000x bootstrap CI), recall and false-alarm rate at the calibrated threshold with one-sided 95% Clopper-Pearson bounds, GPU ms/img median of 20.
4. KSDD2 images are tall and narrow: resize the long side to 448 keeping aspect ratio and pad (no stretching); state this in the report.
5. Label the results "real production images (KolektorSDD2), non-commercial licence; not our partner's parts".
Write experiments/2026-12-27-ksdd2/KSDD2_RESULTS.md + csv (command, commit, seed per number). Report back.
