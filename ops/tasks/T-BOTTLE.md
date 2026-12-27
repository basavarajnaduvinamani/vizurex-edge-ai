# T-BOTTLE: easy-contrast demo pack, MVTec bottle (about 20 min, GPU)
Branch: assets/2026-12-27 (continue it), then merge into build/reviewer-v1 (Claude has released the lock; check ops/lock first).
Same exact recipe as T-ASSETS (ViT-S/14, 448 px, k=16 from bottle TRAIN-good seed 0, conformal alpha 3% on remaining train-good), on MVTec AD bottle: 2 good + one file index 000 from each defect folder (broken_large, broken_small, contamination). No cherry-picking.
Save to app/visurex_app/static/demo/mvtec_bottle/ (jpg, overlay png, json, calibration.json, README with licence). Report the table (file, type, score, threshold, flagged).
