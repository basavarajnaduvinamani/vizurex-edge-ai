# Frozen expectations before H/B

This is a prediction record,not measured H/B results. Cross-dataset numeric predictions are UNKNOWN unless a matching published comparator is explicitly listed below; these are not calibrated forecasts. VisA H expectation is the selected T performance with selection optimism; H was globally seen by older baselines. Selection report: C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\accuracy-worktree\experiments\2026-12-28-accuracy\results\SELECTION_owner1000.json

Pre-registered point bar percategory: recall>=90% at the frozen normal-only threshold AND FA<=5%; report95%CP lower/upper bounds and n. Oracle recall at<=5%FA is test-selected and separate. No pooled product claim below300defects; AD2 repeated lighting views are not independent parts. Screw and macaroni2 are shown even if they miss. No retuning on H/MVTec/KSDD2/AD2; any new model choice needs a newversion and freeze. Private-test submission not authorized.

## Explicit prospective fields
- MVTec AD expected macro AUROC: 0.983 (published AnomalyDINO448 matching-setting comparator,not a measured result; UNKNOWN for other settings). Source: https://github.com/dammsi/AnomalyDINO atdd35b0f1f6ff6146d196fe4efd3457a58ebcb1e0 .
- KSDD2 expected macro AUROC: UNKNOWN; no defensible transfer forecast from VisA.
- AD2 expected macro AUROC: UNKNOWN; new benchmark/version.
- VisA H macro point prior: 0.9508814814814815 from selected T results,with selection optimism.
- Macaroni2 H recall point prior: 0.35333333333333333 from selected T results,not measured H.
- Screw recall: UNKNOWN; keep original screw MISS visible.

Latency decision: latency bar changed by owner before freeze, from 150 to 1000 ms. Existing100-image uncached timing reused; no timing rerun. Source: OWNER_DECISION.json and experiments\2026-12-28-accuracy\results\gates\latency100_dinov2_vits14_448_k16_last_r45_fp16False_policya9d28f81_owner1000.json

## Tune-half (T) expectations appended by run_all.py before commit (not H/B results)
Policy: visa_dinov2_vits14_448_k16_Llast_mauto_r45_hub overrides(res672)=['macaroni2', 'pcb1', 'pcb2', 'pcb3']; VisA T macro 0.9509. Expected VisA H macro AUROC ~ 0.9509 (selection optimism).
Pass rule per category: recall >= 90% at the frozen normal-only threshold AND FA <= 5%; 95% Clopper-Pearson bounds reported for both; ORACLE recall@<=5%FA reported separately.

|category|T AUROC mean+-std|T recall mean|recall CP lo (s0,s1,s2)|T FA mean|n_good/n_bad|
|---|---|---|---|---|---|
|candle|0.9399+-0.0091|0.667|0.492,0.512,0.554|0.047|50/50|
|capsules|0.9964+-0.0034|0.953|0.894,0.782,0.894|0.033|30/50|
|cashew|0.9435+-0.0149|0.827|0.663,0.757,0.663|0.067|25/50|
|chewinggum|0.9992+-0.0000|0.987|0.894,0.929,0.894|0.027|25/50|
|fryum|0.9755+-0.0080|0.920|0.808,0.808,0.808|0.053|25/50|
|macaroni1|0.9009+-0.0136|0.660|0.554,0.492,0.492|0.107|50/50|
|macaroni2|0.8020+-0.0219|0.353|0.131,0.282,0.264|0.080|50/50|
|pcb1|0.9589+-0.0151|0.860|0.709,0.733,0.757|0.060|50/50|
|pcb2|0.9537+-0.0018|0.753|0.533,0.663,0.640|0.027|50/50|
|pcb3|0.9651+-0.0083|0.767|0.597,0.686,0.597|0.027|50/50|
|pcb4|0.9885+-0.0021|0.813|0.618,0.733,0.686|0.013|50/50|
|pipe_fryum|0.9869+-0.0088|0.860|0.709,0.709,0.782|0.027|25/50|

- macaroni2 expected recall at frozen threshold: 0.353 (T; CP lower bounds 0.131, 0.282, 0.264). Expected pass: NO.
- screw (MVTec, DEVELOPMENT): no VisA T analogue; expectation UNKNOWN, shown regardless.
