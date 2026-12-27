# T-VISA DONE

Source branch: assets/2026-12-27, commit 51cb95bb6446dc4006f7e74bee81a546f90bb8ba.

Smoke run, not pre-registered: all 12 official VisA categories, k=8 and k=16, seed 0 only. Official 1cls split, 20% train-normal calibration holdout, same DINOv2 448 cosine/top-1% recipe as KSDD2. No field/partner or seed-stability claim.

Official archive: 1,929,840,640 bytes, SHA256 2eb8690c803ab37de0324772964100169ec8ba1fa3f7e94291c9ca673f40f362. Source repo commit 2a692ab575001cbde74d402d897a7286086c6199. Official CSV has 10,821 images across 12 categories. CC BY 4.0 licence retained.

|Category|k|AUROC|95% bootstrap CI|Caught/defective|False alarms/good|Calibration n|
|---|---|---|---|---|---|---|
|candle|16|0.9452|[0.91469, 0.9692]|62/100|4/100|180|
|candle|8|0.9358000000000001|[0.9043975, 0.9646]|62/100|3/100|180|
|capsules|16|0.9443333333333332|[0.9028333333333334, 0.9765083333333333]|35/100|1/60|108|
|capsules|8|0.9481666666666667|[0.9146625, 0.9758333333333332]|26/100|0/60|108|
|cashew|16|0.9342|[0.892995, 0.9643999999999999]|69/100|1/50|90|
|cashew|8|0.9574|[0.9257949999999999, 0.983205]|60/100|0/50|90|
|chewinggum|16|0.9763999999999999|[0.9539900000000001, 0.9936050000000001]|85/100|0/50|90|
|chewinggum|8|0.9722|[0.9463999999999999, 0.9924099999999999]|90/100|2/50|90|
|fryum|16|0.9180000000000001|[0.8719800000000001, 0.9566]|60/100|1/50|90|
|fryum|8|0.8958|[0.8413900000000001, 0.942405]|51/100|2/50|90|
|macaroni1|16|0.7969|[0.7350825, 0.8575025]|9/100|2/100|180|
|macaroni1|8|0.8237|[0.764885, 0.8780075]|18/100|2/100|180|
|macaroni2|16|0.7397|[0.674185, 0.8067150000000001]|25/100|4/100|180|
|macaroni2|8|0.7131|[0.6396674999999999, 0.7810125]|0/100|3/100|180|
|pcb1|16|0.8569000000000001|[0.8004824999999999, 0.903315]|25/100|5/100|180|
|pcb1|8|0.8588|[0.801495, 0.9071]|24/100|3/100|180|
|pcb2|16|0.8466999999999999|[0.7925750000000001, 0.8964274999999999]|26/100|4/100|180|
|pcb2|8|0.8288000000000001|[0.7728900000000001, 0.8788149999999999]|30/100|5/100|180|
|pcb3|16|0.8931683168316832|[0.8484059405940594, 0.9348539603960396]|23/100|1/101|181|
|pcb3|8|0.8826732673267327|[0.8335618811881189, 0.9274381188118812]|27/100|3/101|181|
|pcb4|16|0.9309900990099009|[0.8927698019801981, 0.96525]|60/100|8/101|180|
|pcb4|8|0.9368316831683168|[0.8993019801980199, 0.9658539603960395]|52/100|4/101|180|
|pipe_fryum|16|0.972|[0.9463999999999999, 0.990805]|90/100|5/50|90|
|pipe_fryum|8|0.9632000000000001|[0.9294, 0.9882050000000001]|86/100|4/50|90|

Sources: experiments/2026-12-27-visa/results.csv, rows/*.json, scores/*.npz, splits/*.json, smoke/*.json, download_receipt.json, archive_inventory.csv, 1cls.csv, feature_extraction/*.json, environment.json and validation.json.

Validation passed for 24 conditions: saved-score AUROC/counts/threshold arithmetic, official split membership, normal-only references, disjoint pool/calibration/test paths, no personal Windows paths in results.csv. Exact commands are in PROTOCOL.md and row JSON. Stratified bootstrap n=1000, seed 20261227; recall lower and false-alarm upper limits are one-sided 95% Clopper-Pearson. No reference-seed uncertainty from a single seed.

No benchmark images were committed. Raw archive/data retained locally; only regenerable per-category feature .npy caches removed after both score arrays and result rows were saved. Feature timings and extraction peaks preserved separately. Scoring timings are component sums, not capture-to-answer timing.

Latency CSV privacy check: experiments/2026-12-27-latency/latency.csv contains no personal Windows paths; raw runtime JSON commands retain provenance. MPDD remains blocked on the official sign-in host and is superseded by this card, not represented as executed.

Next: Claude merges assets into build/reviewer-v1 and hands off T-B7b; Codex then runs the final protected-preview gates. Production untouched.
