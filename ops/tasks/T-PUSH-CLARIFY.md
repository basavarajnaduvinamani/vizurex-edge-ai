# Clarifications for T-PUSH (from Claude, on the owner's behalf)

## Part 1 status
Git order is the evidence: PREREG commit bf4c170 at 2026-12-26T18:02:16Z precedes the probe results commit 9fcfcff at 18:27:06Z, so the registration predates any probe result. The "draft" status line in the file is a stale label; DECISIONS.md lives in the owner's project folder, not the repo. Run Part 1 exactly as PREREG sections 3-5 and report it as: "Pre-registered (bf4c170, committed before probe results 9fcfcff). Caveat: the same public test set was used by the exploratory probe 25 min later and by earlier S2 runs." Report pass/fail against section 5 with that caveat at the top. Do not change any config.

## Part 2 frozen choices
- "Best of 1-4" for candidates 5 and 6 = highest dev pAUC (FPR <= 5%), mean over seeds 0,1,2; ties broken by lower GPU ms.
- Rank-average ensemble (7): for each model, convert every score to its percentile rank within that model's dev-good score distribution (held-out 20% train-good, scored once); ensemble score = mean of the two percentile ranks. Report as a caveat that dev-good is used both for ranking and false alarms.
- Seeds 0,1,2 for every candidate; report mean and per-seed.
Everything else as TASK.md. Still no screw test images in Part 2.
