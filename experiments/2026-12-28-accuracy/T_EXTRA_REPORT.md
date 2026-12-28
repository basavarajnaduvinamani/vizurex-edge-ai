# T-EXTRA: exploratory results

Both requested components are complete before the 23:00 IST stop. These are MVTec development results: the test images were already scored. The frozen configuration and model code are unchanged. The k=16, seed-0 values were reused from Phase B.

## C: warm CPU scoring

|Field|Saved value|Source|
|---|---|---|
|hardware|12th Gen Intel(R) Core(TM) i5-12450H|results/extra/cpu_latency.json|
|torch_version|2.7.0+cu126|results/extra/cpu_latency.json|
|threads|4|results/extra/cpu_latency.json|
|n_warmup|20|results/extra/cpu_latency.json|
|n_timed|100|results/extra/cpu_latency.json|
|p50_ms|704.4738499826053|results/extra/cpu_latency.json|
|p50_ci95|[695.2309000043897, 719.065050012432]|results/extra/cpu_latency.json|
|p95_ms|779.2951000184985|results/extra/cpu_latency.json|
|p95_ci95|[766.2554150010692, 802.0240150086465]|results/extra/cpu_latency.json|
|mean_ms|708.8259079999989|results/extra/cpu_latency.json|
|mean_ci95|[700.103666175899, 717.4052142506553]|results/extra/cpu_latency.json|
|bar_ms|1000|results/extra/cpu_latency.json|
|cuda_visible_devices|-1|results/extra/cpu_latency.json|

Timing includes image decoding, resizing, encoding, PCA masking, nearest-neighbour search and scoring. Bank enrollment is excluded. This measures warm PyTorch scoring on this laptop; it does not measure ONNX, phone, glasses, camera or network latency.

## D: macro AUROC over the five fixed categories

|k|Image AUROC|95% image bootstrap CI|Categories|Source|
|---|---|---|---|---|
|16|0.9746871334561241|[0.9604113282971649, 0.9865939223423031]|5|results/extra/fewshot.json|
|8|0.9760720321284457|[0.9619967628251064, 0.9874698840786277]|5|results/extra/fewshot.json|
|4|0.9699629153421319|[0.9542985229955792, 0.9832814061826132]|5|results/extra/fewshot.json|
|1|0.9648573157300442|[0.9488636342701504, 0.9790515320134963]|5|results/extra/fewshot.json|

Only reference seed 0 was evaluated. These conditional image intervals do not capture reference-seed or unseen-category variation. The JSON contains each category’s counts, Clopper–Pearson intervals, thresholds and row wall time. The first k=8 row includes shared feature extraction; later rows reuse it. Row wall times are therefore not comparable per-image latency measurements.

## Execution deviation

C was attempted first, but its CUDA-isolation check failed before any warm-up or timed inference. The launcher advanced to D too early. The zero-sample failure record was preserved. After D finished, C was measured using CUDA_VISIBLE_DEVICES=-1, which masks all CUDA devices on Windows. Runtime checks confirmed that CUDA was unavailable and the model and bank were on CPU. No completed measurement was rerun. D may have warmed filesystem caches; this is not a cold-storage benchmark. The audit is in results/extra/T_EXTRA_C_SETUP_RECOVERY.json.

Strongest result: 100 CPU timings and all 15 curve rows are saved, with intervals and a commit for every row.
Weakest gap: development data, one reference seed, and the documented execution-order deviation.
Next: review these exploratory results; no further experiments or production action.
