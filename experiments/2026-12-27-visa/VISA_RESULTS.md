# VisA results

Smoke run, not pre-registered. One seed (0); no claim of stability across seeds or partner validation.
Official 1cls split. Floor(20% train normals), RNG seed 0, held out for calibration; references from the remaining pool. DINOv2 ViT-S/14 FP32, long side 448 with centred black padding, ImageNet normalization; cosine 1-NN, mean top ceil(1% of 1024)=11 patches. No masking or augmentation. Same method/split recipe as the KolektorSDD2 smoke; 3% conformal threshold rank ceil((n_cal+1)*0.97), strict >.

|category|k|AUROC [95% stratified bootstrap CI]|caught/defects|false alarms/good|cal n|
|---|---|---|---|---|---|
|candle|16|0.9452 [0.91469, 0.9692]|62/100|4/100|180|
|candle|8|0.9358000000000001 [0.9043975, 0.9646]|62/100|3/100|180|
|capsules|16|0.9443333333333332 [0.9028333333333334, 0.9765083333333333]|35/100|1/60|108|
|capsules|8|0.9481666666666667 [0.9146625, 0.9758333333333332]|26/100|0/60|108|
|cashew|16|0.9342 [0.892995, 0.9643999999999999]|69/100|1/50|90|
|cashew|8|0.9574 [0.9257949999999999, 0.983205]|60/100|0/50|90|
|chewinggum|16|0.9763999999999999 [0.9539900000000001, 0.9936050000000001]|85/100|0/50|90|
|chewinggum|8|0.9722 [0.9463999999999999, 0.9924099999999999]|90/100|2/50|90|
|fryum|16|0.9180000000000001 [0.8719800000000001, 0.9566]|60/100|1/50|90|
|fryum|8|0.8958 [0.8413900000000001, 0.942405]|51/100|2/50|90|
|macaroni1|16|0.7969 [0.7350825, 0.8575025]|9/100|2/100|180|
|macaroni1|8|0.8237 [0.764885, 0.8780075]|18/100|2/100|180|
|macaroni2|16|0.7397 [0.674185, 0.8067150000000001]|25/100|4/100|180|
|macaroni2|8|0.7131 [0.6396674999999999, 0.7810125]|0/100|3/100|180|
|pcb1|16|0.8569000000000001 [0.8004824999999999, 0.903315]|25/100|5/100|180|
|pcb1|8|0.8588 [0.801495, 0.9071]|24/100|3/100|180|
|pcb2|16|0.8466999999999999 [0.7925750000000001, 0.8964274999999999]|26/100|4/100|180|
|pcb2|8|0.8288000000000001 [0.7728900000000001, 0.8788149999999999]|30/100|5/100|180|
|pcb3|16|0.8931683168316832 [0.8484059405940594, 0.9348539603960396]|23/100|1/101|181|
|pcb3|8|0.8826732673267327 [0.8335618811881189, 0.9274381188118812]|27/100|3/101|181|
|pcb4|16|0.9309900990099009 [0.8927698019801981, 0.96525]|60/100|8/101|180|
|pcb4|8|0.9368316831683168 [0.8993019801980199, 0.9658539603960395]|52/100|4/101|180|
|pipe_fryum|16|0.972 [0.9463999999999999, 0.990805]|90/100|5/50|90|
|pipe_fryum|8|0.9632000000000001 [0.9294, 0.9882050000000001]|86/100|4/50|90|

CI: 1000 stratified bootstrap resamples, seed 20261227. Recall lower and false-alarm upper bounds are one-sided 95% Clopper-Pearson. These do not include reference-seed variability. Incomplete categories have no result. Timing sums separately measured encoder and warm search; n and scope are in CSV/JSON. Scores, exact splits, reference filenames and execution commits are retained.

Dataset: Zou et al., Spot-the-Difference Self-Supervised Pre-training for Anomaly Detection and Segmentation (ECCV 2022); official amazon-science/spot-diff archive, CC BY 4.0. Method follows AnomalyDINO (Damm et al., WACV 2025); this is an external-data smoke, not a novel method.

Memory scope: results.csv peak_cuda_bytes is the detector/search phase after releasing the encoder. Encoder extraction peaks and all measured forward times are in feature_extraction/<category>.json. Neither is a whole-app memory measurement.
