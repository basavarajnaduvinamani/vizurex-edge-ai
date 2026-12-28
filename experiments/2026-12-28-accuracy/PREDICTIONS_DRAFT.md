# PREDICTIONS — DRAFT (not the freeze record)

**DRAFT.** Written by Claude from VisA tune-half (T) rows committed at 58acf1e (A1 only; A3 672px rows for macaroni2/pcb1 exist only on the laptop and are not included). `run_all.py` regenerates the real `PREDICTIONS.md` through `freeze_candidate.py` after the 100-image latency gate; this file is never the freeze.

Provisional winner under the PROTOCOL rule: `visa_dinov2_vits14_448_k16_Llast_mauto_r45_hub` (ViT-S/14 448 FP32, k16, rot45). VisA T macro 0.9406. ViT-B FP16 is latency-ineligible (A2) and A2b full-shot is incomplete, so neither can be selected. A3 res-672 overrides may replace macaroni2/pcb1-3 if their 3-seed T mean beats the 448 mean.

Pass rule per category: recall >= 90% at the frozen normal-only threshold AND FA <= 5%; 95% Clopper-Pearson bounds reported. ORACLE recall at <=5% FA is reported separately and is not the headline.

- VisA H macro AUROC expected: about 0.941 (T value; optimistic because of selection).
- MVTec AD macro AUROC expected: 0.983 (published AnomalyDINO-S448 k16 comparator, not measured here). DEVELOPMENT.
- KSDD2: UNKNOWN. MVTec AD 2 (partial, vial/wallplugs): UNKNOWN.
- macaroni2 recall at the frozen threshold expected: 0.220 on T (CP lower bounds per seed 0.013, 0.162, 0.195), so it is expected to FAIL the 90% bar unless A3 changes it.
- screw (MVTec): UNKNOWN, no VisA analogue. Shown even if it fails.

|category|T AUROC mean+-std (3 seeds)|T recall mean|T FA mean|expected to pass the 90%/5% bar|
|---|---|---|---|---|
|candle|0.9399+-0.0091|0.667|0.047|no|
|capsules|0.9964+-0.0034|0.953|0.033|yes|
|cashew|0.9435+-0.0149|0.827|0.067|no|
|chewinggum|0.9992+-0.0000|0.987|0.027|yes|
|fryum|0.9755+-0.0080|0.920|0.053|no|
|macaroni1|0.9009+-0.0136|0.660|0.107|no|
|macaroni2|0.7635+-0.0320|0.220|0.087|no|
|pcb1|0.9353+-0.0248|0.707|0.033|no|
|pcb2|0.9168+-0.0080|0.593|0.020|no|
|pcb3|0.9412+-0.0048|0.547|0.007|no|
|pcb4|0.9885+-0.0021|0.813|0.013|no|
|pipe_fryum|0.9869+-0.0088|0.860|0.027|no|
