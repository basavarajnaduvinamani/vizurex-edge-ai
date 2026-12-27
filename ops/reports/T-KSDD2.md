# T-KSDD2 — running, k=16 complete

Data provenance, canonical counts, exact archive duplicates and fixed split are committed on exp/2026-12-27-ksdd2. Ten-normal smoke passed. All three k=16 seeds are pushed through 2db3880. Full-reference conditions are in progress; k=8/64 are queued. No final benchmark verdict yet.

|k|seed|AUROC|95% bootstrap interval|caught /110|false alarms /894|component median ms, n=20|
|---|---|---|---|---|---|---|
|16|0|0.9589282082570674|[0.9310644193613992, 0.9794338519422413]|73|17|70.38135000038892|
|16|1|0.959253609924751|[0.9278691275167785, 0.9815759101077894]|75|6|70.94755000434816|
|16|2|0.9529794590197275|[0.9211607687614398, 0.9756169920683344]|77|18|70.56474998535123|

Source per row: experiments/2026-12-27-ksdd2/rows/k<k>_seed<seed>.json; NPZ scores/labels and results.csv are saved alongside. Intervals: 1,000 stratified bootstrap draws; one-sided Clopper-Pearson bounds in JSON. Component timing adds actual cached encoder forward/CPU-copy cost to warm-search cost, excludes decode/resize, and is not fresh capture end-to-end latency.

Counts: train total 2,331 = 2,085 good +246 excluded defective; test 1,004 =894 good +110 defective. Calibration417, reference pool1668. Exact filenames in split.json. Mask-free aspect-preserving long-side448 plus black square padding. The official task expected train2085; that number is normals, not total.

Runtime issue: one seed1 checkpoint replacement hit a transient Windows PermissionError. Saved scores remained intact; added bounded retry (3505de7), resumed from its checkpoint. No scoring or protocol change.

Real production images (KolektorSDD2), non-commercial licence; not our partner's parts.
