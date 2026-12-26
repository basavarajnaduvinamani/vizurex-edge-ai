# Fixed train-good calibrated screw evaluation

Registration bf4c170e710c612a015c5bbd699783e401987e2d was committed before the probe result commit 9fcfcff. Caveat: the same public test set was used by the exploratory probe and earlier S2 runs. The task owner requested pre-registered reporting with this caveat. Results are conditional on this benchmark.

Primary criterion: MISS (0/3 seeds pass; at least 2 required).

| Size | Rotation | k | Seed | AUROC | Caught /119 | Recall LB95 | FA /41 | FA UB95 | Rule |
|---|---|---|---|---|---|---|---|---|---|
| 448 | True | 8 | 0 | 0.918016 | 56 | 0.392342 | 0 | 0.070461 | MISS |
| 448 | True | 8 | 1 | 0.953679 | 67 | 0.483484 | 0 | 0.070461 | MISS |
| 448 | True | 8 | 2 | 0.920271 | 48 | 0.327666 | 0 | 0.070461 | MISS |
| 448 | True | 16 | 0 | 0.938307 | 58 | 0.408724 | 1 | 0.110553 | MISS |
| 448 | True | 16 | 1 | 0.931543 | 66 | 0.475093 | 1 | 0.110553 | MISS |
| 448 | True | 16 | 2 | 0.905718 | 81 | 0.603296 | 4 | 0.209505 | MISS |
| 224 | False | 8 | 0 | 0.814921 | 24 | 0.143138 | 1 | 0.110553 | MISS |
| 224 | False | 8 | 1 | 0.823939 | 45 | 0.303775 | 2 | 0.145706 | MISS |
| 224 | False | 8 | 2 | 0.780283 | 29 | 0.180165 | 2 | 0.145706 | MISS |

Thresholds use all 320 minus k train-good images, with disjoint references drawn by the existing seeded sampler. Conformal ranks use ceil((n+1)(1-alpha)), with strict greater-than decisions. The CSV includes bootstrap AUROC intervals (1000 stratified draws, seed 20261227), exact one-sided Clopper-Pearson bounds, dataset hash, commands, execution commits, and descriptive 1% alpha recall. No prospective <=5% false-alarm claim can be established from only 41 good test images.

Command: python -B experiments/2026-12-27-push/confirmatory.py
Execution commit: 58e215e1fa8423830980ca85f1ccc688b8bf6ced
Official eight-angle augmentation from AnomalyDINO dd35b0f1f6ff6146d196fe4efd3457a58ebcb1e0. The 448 inputs resize to 512 then centre crop. The comparator uses resize 256 then crop 224. These follow the existing probe transforms.
