# Dev laptop scoring latency

One fixed in-memory RGB calibration image; preprocess+encoder+nearest-neighbour search+score/decision.20 warmups then200 timed runs per runtime. No disk/image decode in timing, no network/camera/app/TTS. Same448px model and16-reference bank. Four CPU math threads.

|Runtime|Hardware|p50 ms [95% block-bootstrap CI]|p95 ms [95% CI]|
|---|---|---|---|
|torch_cuda|NVIDIA GeForce GTX 1650|78.53780000004917 [78.09226124991255, 79.08890000544488]|81.32657001260668 [80.88173002179246, 81.85618501156569]|
|torch_cpu|12th Gen Intel(R) Core(TM) i5-12450H|636.9800499815028 [633.1122450174007, 640.2804174998892]|671.7839699849719 [660.4516817497279, 696.4111599998431]|
|ort_cpu|12th Gen Intel(R) Core(TM) i5-12450H|610.8549000055064 [561.8623999907868, 619.6066999982577]|656.2715499821934 [639.7357050067511, 664.9116699889419]|

GPU uses the existing Torch CUDA patch scorer, including its CPU feature-copy/normalization path; CPU encoder rows share a NumPy exact cosine1NN search. Per-runtime JSON contains every timing,command,commit and version. CPU name was read from Win32_Processor.
Label: dev laptop, scoring only, not end-to-end capture. One image and one laptop do not establish workload or device-population latency. Intervals use1000 circular moving-block resamples with block10 and fixed seed20261227.
