# Fixed old-recipe reconstruction and display export

Recorded before this reconstruction run on 27 December 2026. Implements T-INDUSTRY parts4 and6; it does not evaluate any T-PUSH dev-selected winner.

The public screw test set was already inspected in earlier project work. This is a frozen reconstruction plan for missing per-image display records, not new confirmatory evidence or a restored unseen holdout. Reconstructed scores will be labelled with today's actual provenance, not described as recovered original saved scores.

- Old exploratory condition only: timm pretrained DINOv2 ViT-S/14,448px, resize512 then centre-crop448, ImageNet normalization, no rotation/mask/augmentation, cosine1NN and mean of the largest ceil(1% of1024)=11 patch distances.
- k=16, seeds0,1,2 using the existing select_shots sampler on the320 normal train images. Remaining304 train-good images set the conformal alpha3% threshold: rank ceil(305*.97)=296, strict score>threshold.
- Reuse the saved ordinary448 train/test feature caches produced by the fixed confirmatory runner. Verify image ordering/labels against that runner's saved labels. Do not extract a new test feature set or tune any parameter from scores.
- Before publishing, seed0 threshold and the six fixed demo scores must match the existing pack within0.00001. If they do not, stop and report the discrepancy; do not retune.
- Published comparator: original S2 DINOv2 ViT-S/14 at224,k8,seeds0,1,2. Copy its saved per-image predictions and calibration threshold unchanged. Do not substitute the later confirmatory comparator.
- KSDD2: copy saved full-pool seed1 scores and threshold unchanged, with1004 official test filenames from the saved split.
- Publish all per-image rows and per-defect-type counts/recall. Include exact two-sided95% binomial intervals per seed; do not treat repeated images across seeds as independent observations.
- Display export: all160 screw test images,41good+119defective, fixed shuffled ordering with NumPy default_rng(0), opaque ids t001..t160, original and heatmap WebP long-side480,q80. Heatmaps use the old exploratory seed0 bank and must reproduce each stored/reconstructed score within0.00001. No selection by score.
- Also export the first20 KSDD2 defective and first20 good test filenames, with saved full-pool seed1 scores, under its own testset folder. These are display examples, not an unbiased pilot or new accuracy estimate.
- Retain all misses and false alarms. No new screw-test evaluation of a selected dev model is authorized by this plan.
