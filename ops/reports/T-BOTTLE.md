# T-BOTTLE

Assets pushed at bef041d on assets/2026-12-27. Build merge deferred because Claude holds ops/lock/build-reviewer-v1; Claude can merge this branch. No application pages changed.

|File|Type|Score|Threshold|Flagged|
|---|---|---|---|---|
|data/raw/mvtec_ad/bottle/test/broken_large/000.png|broken_large|0.35430094599723816|0.1628868132829666|True|
|data/raw/mvtec_ad/bottle/test/broken_small/000.png|broken_small|0.23924502730369568|0.1628868132829666|True|
|data/raw/mvtec_ad/bottle/test/contamination/000.png|contamination|0.44852492213249207|0.1628868132829666|True|
|data/raw/mvtec_ad/bottle/test/good/000.png|good|0.09440059959888458|0.1628868132829666|False|
|data/raw/mvtec_ad/bottle/test/good/001.png|good|0.1620934158563614|0.1628868132829666|False|

Fixed filenames, no cherry-picking. k=16 seed 0, 193 independent train-good calibration images; conformal rank 189, alpha .03. Five display cases are not an accuracy estimate. Original/overlay dimensions verified; broken-small overlay visually reviewed. Generator b77289d; output bef041d.

Follow-up d6dfae9: reference manifest uses browser-safe forward slashes; latest assets branch includes both commits.

Integration verified: assets head d6dfae9 is an ancestor of build/reviewer-v1; merge d0f16bc, generated results at 32c08ef.
