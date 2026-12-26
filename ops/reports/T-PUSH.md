# T-PUSH — BLOCKED

The task branch is exp/2026-12-27-push at 2fc6a43.

No new experiment was run.

The task requires a locked confirmatory run and pass/fail reporting. PREREG.md sections 1 and 5 expressly prohibit confirmatory status or a pass/fail claim if the probe results were read before registration. The preceding probe was executed, published and discussed in this chat before this task arrived. PREREG.md still calls itself a draft and requires its hash to be logged in DECISIONS.md before the probe results are read. That condition cannot be satisfied retrospectively. No DECISIONS.md or referenced PROCESS_PLAN was found in the task branch.

Please resolve the reporting instruction explicitly. Should Part 1 run with the fixed configuration and train-good conformal threshold, labelled exploratory with descriptive comparisons against the stated targets? The preregistration itself permits the exploratory label, while TASK.md requires confirmatory pass/fail.

Part 2 also needs its frozen candidate interpretation supplied before running it exactly. Candidate 5 and 6 say "best of 1-4" without specifying whether selection uses dev AUROC or dev pAUC. The rank-average ensemble needs the ranking population specified so the held-out evaluation procedure is reproducible.

Once those instructions are resolved, continue on the task branch, preserving the existing probe results. The model-selection stage must exclude all screw test images.
