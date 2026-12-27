# DEV results — checkpoint, incomplete

The GPU search was paused by T-PRIORITY for T-BOTTLE and T-KSDD2. Completed rows below are immutable checkpoints, not a selected winner. No screw test images were opened by this search.

|Candidate|Seed|AUROC|Standardized pAUC up to 5% FPR|Recall|False alarms|GPU component median ms (n=20)|Source|
|---|---|---|---|---|---|---|---|
|c1_dino448_k16|0|0.8985595703125|0.677734375|0.5546875|0.046875|108.02349998266436|dev_rows/c1_dino448_k16-0.json|
|c1_dino448_k16|1|0.904541015625|0.6960136217948718|0.734375|0.046875|108.69330001878552|dev_rows/c1_dino448_k16-1.json|
|c1_dino448_k16|2|0.899169921875|0.7047776442307692|0.6953125|0.046875|108.24019998835865|dev_rows/c1_dino448_k16-2.json|
|c2_patchcore320|0|0.919189453125|0.8332331730769231|0.796875|0.046875|164.5591999986209|dev_rows/c2_patchcore320-0.json|
|c2_patchcore320|1|0.9140625|0.8322315705128205|0.8046875|0.046875|164.32375001022592|dev_rows/c2_patchcore320-1.json|

Each row uses 64 held-out train-good images and 128 seeded synthetic defects (two per good image). OOD metal_nut/grid counts are separate in JSON, not transfer accuracy. Candidate 1 has three completed seeds; PatchCore 320 has two. No three-seed PatchCore mean, paired bootstrap comparison or winner is available yet. Candidate 2 at 512 and candidates 3–7 remain pending.

Commands and execution commits are recorded in each row; dev_split.json lists every source. Scores and source-image clusters are retained in dev_scores/*.npz for the planned paired bootstrap.
