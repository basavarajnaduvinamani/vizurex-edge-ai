# VisureX mailbox checkpoint â€” 27 December 2026

This supplements the historical RESUME_FACTS_VisureX.md; it does not replace earlier results. KSDD2 is now complete (twelve conditions; source be236a3). Experiment sources below are on exp/2026-12-27-ksdd2; asset sources are on assets/2026-12-27. No factory deployment is established by this work.

| Fact | Number or status | Source file |
|---|---|---|
| Fixed bottle demonstration cases | 2 normal images pass; 3 defective images flagged; n=5 deterministic examples, no population accuracy estimate | app/visurex_app/static/demo/mvtec_bottle/*.json; ops/reports/T-BOTTLE.md |
| Exact screw reference images exported | 16, each below 80 KB; fixed seed 0 | app/visurex_app/static/demo/mvtec_screw/refs/refs.json; ops/reports/T-REFS.md |
| Guided preview verification | 10 route checks; six screenshots across 1440 and 390 widths; no browser errors | build/reports/shots/T-PREVIEW3/checks.json; ops/reports/T-PREVIEW3.md |
| Preview landing budget | LCP 1658.513 ms, 66704 bytes; one cold mobile audit, no uncertainty interval | build/reports/shots/T-PREVIEW3/lighthouse.json |
| KSDD2 split | 417 calibration normals; 1668 reference-pool normals; 110 defective and 894 good test images | experiments/2026-12-27-ksdd2/split.json; dataset_inventory.json |
| First full-reference KSDD2 seed | AUROC 0.9667988610941631, bootstrap 95% CI [0.9391811572096808, 0.986150345739272]; 88/110 defects caught and 18/894 false alarms | experiments/2026-12-27-ksdd2/rows/kfull_seed0.json |
| KSDD2 completion | 12 conditions: k=8/16/64/full, seeds0/1/2; saved score arrays reproduce all reported AUROCs, thresholds and counts | experiments/2026-12-27-ksdd2/validation.json; ops/reports/T-KSDD2.md |

APM: Built an inspection reviewer flow that exposes fixed examples, misses and an unmet assistance-readiness gate; user validation remains pending.

Pre-doc: Evaluated an AnomalyDINO-style DINOv2 nearest-neighbour baseline on a fixed KolektorSDD2 split, retaining uncertainty bounds and missed defects; the twelve-condition benchmark retains missed defects.

SDE: Published a protected guided-demo preview and verified its routes, reference images, mobile screenshots and landing budget without changing production.

## Do not say
- Factory-ready, 100% accurate, or no missed defects.
- Validated on partner parts, real Meta glasses, or a field pilot from these results.
- Novel DINOv2/PatchCore method or exact reproduction of AnomalyDINO.
- The component timing sum is fresh capture-to-answer latency.
- The separate dev search is complete (it remains paused/incomplete).

## Interview questions
1. Why keep the missed defects visible? They show the limitation that determines whether inspection assistance is appropriate.
2. How was leakage controlled? References and calibration were split before inference; defective training images were excluded and official test labels did not set the threshold.
3. What is the weakest gap? Public benchmark results do not establish performance on the partner's parts or smart-glasses captures.

## Final reviewer preview checkpoint

Protected preview at c79jrp0go, snapshot78c1af5; draftPR12, no merge. 340Python passes/3optional skips,32static passes,3local and3hosted tour passes. Single cold mobile LCP1796.781ms and102449bytes, no CI. Source: ops/reports/T-B7.md and build/reports/shots/T-B7/. Data-gated T-INDUSTRY additions are pending, not built by this checkpoint.

## VisA smoke checkpoint

|Fact|Number/status|Source|
|---|---|---|
|External-data smoke coverage|12 categories, k8/k16 seed0,24 conditions; saved-score/split checks passed|assets51cb95b: experiments/2026-12-27-visa/validation.json|
|Uncertainty|1000 stratified bootstrap samples per AUROC; one-sided95% recall/FAR bounds; no seed-stability claim|experiments/2026-12-27-visa/benchmark.py; rows/*.json|
|Data provenance|Official VisA1cls split,10,821 images; CC BY4.0|experiments/2026-12-27-visa/1cls.csv; download_receipt.json; LICENSE-DATASET|

Pre-doc extension: Ran a labelled exploratory external-data smoke across all VisA categories, preserving misses, false alarms, exact splits and confidence bounds. Do not say factory-ready, novel method, partner validation, or independent confirmatory study.

## Final preview checkpoint 2026-12-27T19:43:00.754586+00:00

|Fact|Number|Source|
|---|---|---|
|Raw WASM parity maximum, n=6|3.020871769399136e-7|build/reports/T-LIVE-parity.json on assets/2026-12-27|
|Final cold mobile LCP,n=1|1410.421ms|build/reports/lighthouse/T-B7b-final-landing.json|
|Final hosted tour|3 passed|ops/reports/T-B7b.md|

SDE: verified a protected browser inspection preview with SHA-checked downloads and numerical parity guard. APM/pre-doc: no new impact or novelty claim. Do not say physical glasses, pilot, partner validation or production promotion completed. Interview: Does parity imply accuracy? No. Is single-run timing a benchmark? No. What remains? Physical capture validation and known missed defects.

## Final protected preview,28December2026
|Fact|Number/status|Source|
|---|---|---|
|Protectedpreview|1deployment;READY;sourceb94119f|ops/reports/T-PREVIEW-FINAL.json|
|HTTPchecks|4routes+healthpassed;CIinapplicable|ops/reports/T-PREVIEW-FINAL.json|
|Production|Unchanged,HOLD|ops/reports/T-PREVIEW-FINAL.json|

APM: stagedcompletebenchmarkresultsforownerreview. Pre-doc: exposedrecordedresultswithlimits,no newexperimentclaim. SDE: deployedaprotectedpreviewfromanexactcommit.
Do not say:productionpromoted,freshbrowserorLighthousegatespassed,newexperimentrun.
Interview1:Wasproductionchanged?No. Interview2:Weretestsrerun?No;existinggreengateswerereportedbyowner;authenticatedHTTPchecksran. Interview3:Whichsourceisdeployed?b94119f.

## Protectedpreview26f9f4a
|Fact|Number/status|Source|
|---|---|---|
|Preview|1deployment,READY,source26f9f4a|ops/reports/T-PREVIEW-26f9f4a.json|
|Checks|4routes+health;nonstatistical,CIinapplicable|ops/reports/T-PREVIEW-26f9f4a.json|
|Production|Unchanged,HOLD|ops/reports/T-PREVIEW-26f9f4a.json|
APM: stagedresultsforreview. Pre-doc: nonewexperimentclaim. SDE: deployedanexactsourcecommitwithauthenticatedHTTPchecks.
Do not say:productionpromoted,freshbrowserorLighthousegatespassed.
Interview1:Productionchanged?No. Interview2:Testsrerun?OnlyHTTPchecks,nofullsuite. Interview3:Deployedsource?26f9f4a.

## Protected preview8b4d2a8
|Fact|Number/status|Source|
|---|---|---|
|Preview|1deployment,READY,source8b4d2a8|ops/reports/T-PREVIEW-8b4d2a8.json|
|Checks|4routes+healthpassed;nonstatistical,CIinapplicable|ops/reports/T-PREVIEW-8b4d2a8.json|
|Production|Unchanged,HOLD|ops/reports/T-PREVIEW-8b4d2a8.json|
APM: stagedworkforreview. Pre-doc: nonewexperimentclaim. SDE: protectedpreviewfromanexactcommit.
Do not say:productionpromoted,freshbrowserorLighthousegatespassed.
Interview1:Productionchanged?No. Interview2:Suitesrerun?No;authenticatedHTTPchecksran. Interview3:Deployedsource?8b4d2a8.

## Protected preview 88cd5a9
|Fact|Number/status|Source|
|---|---|---|
|Preview|1 deployment, READY, commit 88cd5a9|ops/reports/T-PREVIEW-88cd5a9.json|
|HTTP checks|4 routes + health passed; nonstatistical, CI inapplicable|ops/reports/T-PREVIEW-88cd5a9.json|
|Production|Unchanged, HOLD|ops/reports/T-PREVIEW-88cd5a9.json|
APM: staged the work for review. Pre-doc: no new experiment claim. SDE: deployed an exact commit as a protected preview.
Do not say: production promoted, fresh browser or Lighthouse gates passed.
Interview 1: Was production changed? No. Interview 2: Were suites rerun? No; authenticated HTTP checks ran. Interview 3: Which source is deployed? 88cd5a9.
