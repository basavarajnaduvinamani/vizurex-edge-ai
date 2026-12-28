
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

## Owner1000ms decision and deadline checkpoint
The owner changed the150msbar to1000ms before freeze. Original failed gates remain unchanged;no remeasurement. Freeze: e3df2d1ed99bb715f14cac0b49c4e00e6eb99eb1.
|Fact|Number/status|Source|
|---|---|---|
|Ownerlatencyrequirement|1000ms,not a new timing result|experiments/2026-12-28-accuracy/OWNER_DECISION.json|
|Dataset completion|{"visa": {"status": "COMPLETE", "completed_categories": 12, "missing": []}, "mvtec": {"status": "PARTIAL", "completed_categories": 9, "missing": ["screw", "tile", "toothbrush", "transistor", "wood", "zipper"]}, "ksdd2": {"status": "NOT_RUN", "completed_categories": 0, "missing": ["ksdd2"]}, "mvtec_ad2": {"status": "NOT_RUN", "completed_categories": 0, "missing": []}}|experiments/2026-12-28-accuracy/results/OWNER1000_CHECKPOINT.json|
|Measured recall/FA andCP95|Per completed category andseed;no missing-category extrapolation|experiments/2026-12-28-accuracy/results/phaseB_results.json|

APM: made the changed owner requirement explicit before freezing. Pre-doc: committed predictions beforeH/B,and retained deadline-incomplete results aspartial. SDE: resumable per-image checkpoints and source-verified reuse.
Do not say:fullPhaseBcomplete,allMVTeccomplete,KSDD2testedthisversion,glassesvalidated,1000mscamera-to-verdict.
Interview1:Was thebar changed?Yes,byownerbeforefreeze;oldfailuresremain. Interview2:WasHusedtoselect?No,currentversionselectionusedT;Hwasgloballyseenbyolderwork. Interview3:CanpartialmacrostandforfullMVTec?No.

## Post-preview frozen benchmark completion,28December2026
|Fact|Number/status|Source|
|---|---|---|
|visa completion|COMPLETE;12categories;1082unique test images (counts,CIinapplicable)|experiments/2026-12-28-accuracy/results/POST_PREVIEW_COMPLETION.json|
|mvtec completion|COMPLETE;15categories;1725unique test images (counts,CIinapplicable)|experiments/2026-12-28-accuracy/results/POST_PREVIEW_COMPLETION.json|
|ksdd2 completion|COMPLETE;1categories;1004unique test images (counts,CIinapplicable)|experiments/2026-12-28-accuracy/results/POST_PREVIEW_COMPLETION.json|
|mvtec_ad2 completion|NOT_RUN;0categories;0unique test images (counts,CIinapplicable)|experiments/2026-12-28-accuracy/results/POST_PREVIEW_COMPLETION.json|
|MVTecpixelanalysis|15categories;256pxshorteredge;CINOTMEASURED|experiments/2026-12-28-accuracy/results/POST_PREVIEW_COMPLETION.json|
|Frozenconfigandmodelcode|Unchanged,freezee3df2d1ed99bb715f14cac0b49c4e00e6eb99eb1|experiments/2026-12-28-accuracy/results/POST_PREVIEW_COMPLETION.json|

APM: kept owner latency criteria and visible failure/limits separate from dataset completion. Pre-doc: completed a pre-frozen evaluation with per-seed metrics and CPbounds. SDE: recovered interrupted normal calibration with an audit trail and used canonical dataset indexing.

Do not say:industrialdeploymentvalidated,globallyunseenH,allcategoriespassedoperationalbar,AD2tested,glassesvalidated,native-resolutionpixelresults,previewCIgreen.
Interview1:Didthemodelfreezechange?No,onlytheownerlatencycriterionchangedbeforefreeze;thefrozencodehashesmatch. Interview2:Weretestimagesrerun?Completedpredictionswereskipped;oneinterruptedtraining-normalcalibrationwastransparentlyretried. Interview3:Arethesefieldresults?No,publicbenchmarks,withMVTec/KSDD2labelleddevelopment.
