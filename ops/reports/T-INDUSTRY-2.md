# T-INDUSTRY-2 - DONE

Each runtime:20warmup+200timed runs,one in-memory RGB calibration image,preprocess+encoder+search+score. SourceCSV and each runtimeJSON contain exact measurements,commands,commits and hardware.

|Runtime|Hardware|p50ms [95%block CI]|p95ms [95%block CI]|
|---|---|---|---|
|torch_cuda|NVIDIA GeForce GTX 1650|78.53780000004917 [78.09226124991255, 79.08890000544488]|81.32657001260668 [80.88173002179246, 81.85618501156569]|
|torch_cpu|12th Gen Intel(R) Core(TM) i5-12450H|636.9800499815028 [633.1122450174007, 640.2804174998892]|671.7839699849719 [660.4516817497279, 696.4111599998431]|
|ort_cpu|12th Gen Intel(R) Core(TM) i5-12450H|610.8549000055064 [561.8623999907868, 619.6066999982577]|656.2715499821934 [639.7357050067511, 664.9116699889419]|

Label: dev laptop, scoring only, not end-to-end capture. No disk decode/network/camera/app/TTS included. Four CPU math threads.1000circular moving-block bootstrap draws,block10,seed20261227. Same image/device repetitions do not establish device/workload-population latency.
Sources: experiments/2026-12-27-latency/latency.csv,LATENCY.md,torch_cuda.json,torch_cpu.json,ort_cpu.json. All600raw timings reproduce quantiles. CPU name was read directly from Win32_Processor. GPU path includes the existing CPU feature-copy/normalization path; CPU rows use exact NumPy search.
