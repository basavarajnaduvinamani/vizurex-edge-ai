# T-INDUSTRY-1 - DONE

Assets branch e36a126. Exact exploratory ViT-S14 at448,16 saved references,seed0; normalized little-endian float32 bank [16384,384]. Opset17 encoder87799143bytes; bank25165824bytes. Both below95MB; no chunks needed. SHA256 and preprocessing in bank.json. Threshold copied unchanged from calibration (display0.2157); mean of top ceil(1% of1024)=11 patch distances.

|Sample|Recorded Python|ORT CPU|Absolute difference|Pass <=0.001|
|---|---|---|---|---|
|good_000|0.14997798204421997|0.1499776691198349|3.129243850708008e-07|True|
|good_001|0.15642274916172028|0.15642257034778595|1.7881393432617188e-07|True|
|manipulated_front_000|0.17129845917224884|0.17129863798618317|1.7881393432617188e-07|True|
|scratch_head_000|0.21249175071716309|0.2124914973974228|2.5331974029541016e-07|True|
|thread_side_000|0.17242811620235443|0.17242790758609772|2.086162567138672e-07|True|
|thread_top_000|0.2575720548629761|0.2575720548629761|0.0|True|

Six fixed-source parity checks, no population accuracy claim. Max difference 3.129243850708008e-07. Sources: static/demo/mvtec_screw/model/parity.json and bank.json; exporter under experiments/2026-12-27-industry/.
Runtime issue: optional served-WebP diagnostic paused in the mixed GPU/PyTorch process. Required source-PNG tensors were prepared separately; CPU parity ran in an isolated NumPy/ORT process. Browser Canvas/lossy-image parity is not measured here.
Historical pack stamp11058928 identifies an earlier browser-release artifact, not this encoder checksum; actual encoder SHA256 e20a2f1785230381ff5ffa1d419009716e9d63e83c9b73d16f5d2ffce59252d0.
Model files pushed; GitHub accepted encoder with its >50MiB recommendation warning. No result scores or decisions were edited. No production changes.
