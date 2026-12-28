# A1 completed: source-faithful AnomalyDINO-S on VisA T

72 conditions,12categories,3reference slices at eachk; 1080unique T images. No H scoring in this version. H was seen in older baseline work.

|k|Macro mean|Reference-slice std(ddof1)|Conditional bootstrap95%CI|Target|Gap percentage points|
|---|---|---|---|---|---|
|8|0.9259592592592593|0.003961875932604311|[0.9122257407407406, 0.9398687962962962]|0.925|0.09592592592592153|
|16|0.9406370370370372|0.003936444678617807|[0.9278439814814815, 0.9527929629629631]|0.938|0.26370370370372154|

Both gaps within1percentage point: A1 debug not triggered, proceed A2. Source results/A1_SUMMARY.json, phaseA.csv and scores/*.npz.1000image-stratified draws within fixed categories,shared across3seeds; no new-category/product coverage claim. Paper comparison is approximate because published values use full test; targetk8=.925(repo updated table),original paper rounded .926; k16=.938.

A1 exceeded the15-minute runtime estimate; all72conditions completed before macro calculation. Exact finished UTC timestamps are in CSV. No settings changed and no incomplete macro was extrapolated. Cached p50/p95 fields remain NaN: no E2E latency established. Scalar scores and normal-only96th-percentile thresholds retained; operational misses/false alarms remain. No pixel metric claimed for A1.12research tests passed on latest source.

Branch exp/2026-12-28-accuracy, commit4321908.
