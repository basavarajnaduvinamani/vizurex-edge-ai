
## A1 VisA reproduction,28Dec2026
|Fact|Number|Source|
|---|---|---|
|VisA T macro image AUROC,k8,3reference slices|0.9259592592592593;95%CI[0.9122257407407406, 0.9398687962962962];std(ddof1)0.003961875932604311|experiments/2026-12-28-accuracy/results/A1_SUMMARY.json|
|VisA T macro image AUROC,k16,3reference slices|0.9406370370370372;95%CI[0.9278439814814815, 0.9527929629629631];std(ddof1)0.003936444678617807|experiments/2026-12-28-accuracy/results/A1_SUMMARY.json|
|Unique T images|1080|experiments/2026-12-28-accuracy/results/A1_FACTS.json|
|Research tests|12passed|experiments/2026-12-28-accuracy/results/gates/tests.json|

APM: evaluated normal-only calibration with visible misses and false alarms on public data. Pre-doc: reproduced the published AnomalyDINO baseline on a fixed VisA tuning half with three reference slices and conditional bootstrap intervals. SDE: built a restartable cache with100-image original-path and10-image officialFAISS score guards.

Do not say: novelAnomalyDINO,90%productrecall,150msE2Eachieved,physicalglassesvalidated,globallyunseenH,pilotimpact.
Interview1: IsHgloballyunseen?No,it was in older baseline work. Interview2: DoesAUROCproveoperationalrecall?No,frozen thresholds still miss/falsealarm. Interview3: IscachedtimingE2E?No,100-image uncached freeze test remains required.

## A2 negative timing result
|Fact|Number|Source|
|---|---|---|
|ViT-B FP16 GPU encoder mid+last,n20,p95ms|1033.3047302246093;blockbootstrap95%CI[1032.9580383300781, 1033.465576171875]|experiments/2026-12-28-accuracy/results/gates/vitb_fp16_encoder.json|
|ViT-B FP16 GPU encoder last,n20,p95ms|1031.8863037109375;blockbootstrap95%CI[1031.128369140625, 1032.1126708984375]|experiments/2026-12-28-accuracy/results/gates/vitb_fp16_encoder_last.json|

No B accuracy claim or E2E speed claim. This is a negative constraint result; research/SDE value is measurement and explicit exclusion.

## Lean accuracy resume,28December2026
|Fact|Number|Source|
|---|---|---|
|Completed uncached candidate gates|3,eachn100;allfailed150msp95;timingCIs in source|experiments/2026-12-28-accuracy/results/results.json|
|New-versionH/Bscoring|NOT RUN;noeligiblefreeze|experiments/2026-12-28-accuracy/results/results.json|
|Research guards and orchestration tests|20guards,4orchestrationtests,separate invocations;not CI|experiments/2026-12-28-accuracy/results/gates/final_guards_v2.json;experiments/2026-12-28-accuracy/results/gates/orchestration_tests.json|

APM: retained the product latency requirement and exposed the failed gate. Pre-doc: documented complete tuning results and excluded incomplete or latency-ineligible arms. SDE: implemented freeze-before-evaluation and resumable single-run orchestration.

Do not say:150msE2Eachieved,frozenv1validated,Hunseenbyallpreviouswork,PhaseBcomplete,physicalglassesvalidated,pilotimpact.
Interview1:Why didPhaseBnotrun?Everyeligiblecandidatefailedtheunchangedlatencygate. Interview2:Doesitmeanaccuracyfailed?No;Tperformanceandlatencyareseparate. Interview3:Couldyourerunforabetterlatency?No;thefirstgateiskeptandanyrevisedmodelneedsanexplicitnewversion.
