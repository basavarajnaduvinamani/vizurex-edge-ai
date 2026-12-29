# T-PUSH — DOING

Part 1 is complete and pushed to exp/2026-12-27-push at e38f1c6, with the harness at 58e215e.

Primary criterion: MISS. Zero of three primary seeds pass. Defects caught at the fixed alpha 3% threshold: 56/119, 67/119, 48/119. False alarms: 0/41 for each. Every row, AUROC interval, threshold and exact one-sided binomial bound is in experiments/2026-12-27-push/CONFIRMATORY.md and confirmatory.csv.

The report includes the required caveat about prior public test-set use. The reference set comes from all 320 train-good images, and the remaining images calibrate the conformal threshold.

Part 2 is pending. No dev winner has been selected or tested on screw test images.
