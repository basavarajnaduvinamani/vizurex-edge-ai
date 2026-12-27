# VisA smoke protocol (fixed before result inspection)

Smoke run, not pre-registered. Official VisA 1cls split; seed 0 only; k=8 and k=16. Priority fixed before scores: pcb1, capsules, macaroni1, pcb2, pcb3, pcb4; remaining categories alphabetically if time allows.

Method follows the completed KolektorSDD2 recipe: DINOv2 ViT-S/14, FP32, long side 448, centred black padding to 448 x 448, ImageNet normalization, cosine 1-nearest-neighbour patch distances, mean of top ceil(0.01*1024)=11. No masking, no augmentation, all reference patches retained. Reserve floor(20% train-normal), default_rng(0); independently select each k from remaining pool with default_rng(0), then sort. Official test images never select references, threshold or settings. No train anomalies fit anything.

Conformal threshold: sorted calibration score at rank ceil((n_cal+1)*0.97), strict greater-than. If rank exceeds n_cal, infinity and explicit underpowered flag; at least 33 calibration normals are needed for a finite threshold. AUROC confidence intervals: 1000 stratified bootstrap resamples with seed 20261227. One-sided 95% Clopper-Pearson recall lower / false-alarm upper bounds. No seed-variability claim and no prospective power target, so no production decision from this smoke.

One category at a time, checkpoint every 10 features and 10 scores; normal-only 10-image smoke before full extraction. Each category is committed/pushed separately. Raw data and scientific scores/splits remain; only regenerable embedding caches are removed after both k rows and score arrays have been saved, to avoid exhausting disk. No benchmark images are added to Git.

Command from the assets worktree (research environment, HF_HUB_OFFLINE=1 and existing HF_HOME):
`.venv-fewshot/Scripts/python.exe -u -B experiments/2026-12-27-visa/benchmark.py --category CATEGORY`
The interpreter resides in the parent development workspace. Exact execution commit and timestamps are in each row JSON. Input paths in splits are dataset-relative; no personal Windows path is written to results.csv.
