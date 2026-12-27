# Dev-only search results

IN PROGRESS: no selected winner until every planned condition is complete.

|Config|Mean AUROC [95% CI]|Mean standardized pAUC to 5% FPR [95% CI]|Paired pAUC difference vs candidate1 [95% CI]|Recall by seed|False-alarm rate by seed|GPU median ms by seed (n20 each)|
|---|---|---|---|---|---|---|
|c1_dino448_k16|0.9007568359375 [0.8660481770833334, 0.9327463785807292]|0.6928418803418803 [0.5496127136752137, 0.8415819477831196]|0.0 [0.0, 0.0]|[0.5546875, 0.734375, 0.6953125]|[0.046875, 0.046875, 0.046875]|[108.02349998266436, 108.69330001878552, 108.24019998835865]|

{"draws": 1000, "seed": 20261227, "clusters": 64, "rule": "paired resampling of source-image clusters; each cluster has one good and two synthetic images; average over fixed seeds0/1/2"}

Exploratory dev selection, not multiplicity-adjusted or confirmatory. No prospective power target was registered. Synthetic defects are not real screw defects; no screw test images were opened.

All conditions use64 held-out train-good source images and128 synthetic positives; the remaining256 train-good images form references. Scratch placement is a dark-foreground heuristic, not thread annotation. OOD sanity counts for metal_nut and grid are separate in each row and are not transfer accuracy.
Mask ablation uses the repository reference-fitted PCA foreground approximation: centre-oriented first principal component, positive projection retained for query aggregation; reference bank remains unchanged. It is not an exact AnomalyDINO mask reproduction.
Base candidates report cached feature-extraction-plus-search component timing; ensemble reports a real warm sequential replay including both encoders. Neither is glasses/app capture latency. CPU fallbacks remain explicitly labelled.
Sources: dev_rows/*.json, dev_scores/*.npz, dev_split.json, dev_base_selection.json, dev_summary.json. Commands/commits/seeds in each row. Norm-cache and fit-helper equivalence smokes are in dev_sampler_smoke.json and dev_fit_smoke.json.
No test-set run is authorized here. A new locked preregistration is needed before evaluating a selected configuration on screw test. That public test set was already inspected in earlier project work; preregistration cannot restore an independent unseen holdout. A fresh real-part holdout is needed for independent confirmation.
