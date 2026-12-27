# T-B9: DONE

Branch build/reviewer-v1, commits d9c683e (code, tests, fixtures) and 94cb905 (regenerated results.json and screenshots).

## What changed
1. **Results, "Hardest of 15".** A plain SVG horizontal bar chart of DINOv2 ViT-S/14 k=8 image AUROC for all 15 MVTec AD categories, read from `docs/sprint/S2_RESULTS/summary.json`. Bars run from 0.5 (chance), lowest first. Screw is drawn in the accent colour and labelled "hardest"; bottle is dark grey and labelled "easy contrast". The desktop chart puts the labels in a left column. The phone chart (390 px) stacks each label above its bar. A table fallback (`<details>`) and `aria-labelledby`/`describedby` cover accessibility. No chart library is used.
2. **Try it, part switcher "Screw (hardest) | Bottle (easy contrast)".** Server-rendered links (`?part=bottle`). The Bottle tab is hidden until `app/visurex_app/static/demo/mvtec_bottle/*.json` exists **and** results.json has been regenerated. Bottle numbers use the prefixed keys `bottle.tryit.*`, `bottle.samples.*`, `bottle.calib.*` and `bottle.model.*`, plus the computed keys `bottle.axis.lo/hi` (score-strip axis) and `bottle.image_px`. The note stays computed: "This model misses N of M defects at the current threshold". Live browser run stays screw-only: the bottle page says its result is precomputed.
3. **Results, "Real-production benchmark: KolektorSDD2".** The section and the "Path to factory data" chip both read `ksdd2.status` (queued, running or done). With no results present it shows "Running — results will appear here" and no numbers. When results land, it shows a table per condition (k=8, 16, 64 and full pool): AUROC with 95% CI, recall with its lower bound, false-alarm rate with its upper bound, and n. The table carries the label "Real production images (KolektorSDD2), non-commercial licence; not our partner's parts."

## New results.json keys
| Key | Display | Source |
|---|---|---|
| mvtec.n_categories | 15 | docs/sprint/S2_RESULTS/summary.json |
| mvtec.cat.<category>.auroc_k8 (×15) | screw 0.830 … leather 1.000 | docs/sprint/S2_RESULTS/summary.json |
| ksdd2.status | Running | rule:T-KSDD2 dispatched; no results merged yet |
| ksdd2.<k8/k16/k64/full>.{auroc, auroc_ci_lo, auroc_ci_hi, recall, recall_lb95, false_alarm_rate, fa_ub95, n_good, n_defect, seeds} | when present | the KSDD2 file below |
| text.64 | 64 | rule (presentation constant) |
| bottle.* | when the pack exists | mvtec_bottle JSON files / computed |

## How KSDD2 results get in
The generator `app/scripts/build_results_json.py` reads the first source it finds, in this order:
1. `app/visurex_app/data/ksdd2_results.json`, with `{"conditions":[{"condition":"k8","auroc":..,"auroc_ci95":[lo,hi],"recall":..,"recall_lb95":..,"false_alarm_rate":..,"fa_ub95":..,"n_good":..,"n_defect":..,"seeds":3}, …]}`.
2. Otherwise, any CSV in `experiments/2026-12-27-ksdd2/` on the merged branch that has an AUROC column. Accepted column aliases are listed in `KSDD2_COLUMNS`. When a condition has several seeds, the median seed by AUROC is shown, so its CI and rates stay paired.

If the CSV is missing a column, the generator raises an error instead of guessing.

**Follow-up:** after the KSDD2 branch or the bottle pack is merged, run `python app/scripts/build_results_json.py` and commit results.json. Until then the determinism test fails, as intended.

## Checks
- pytest (app): 194 passed, 2 skipped. 13 new tests in `app/tests/test_reviewer_t_b9.py`: category keys and sources; KSDD2 JSON reader, CSV median seed, and the missing-column error; absent, queued and present renders, each with the visible-number source check; the Bottle tab hidden without a pack and shown with the fixture pack; bottle keys; screw page unchanged.
- Fixtures: `app/tests/fixtures/ksdd2/` and `app/tests/fixtures/mvtec_bottle/` hold invented numbers and grey images. They are tests only and never served.
- `test_results_path_to_factory_data` now reads the chip from `ksdd2.status`. Before, it was hard-coded to "Queued".
- node static tests: 25/25 passed. ruff: clean.
- Playwright: 19/19 passed, including the new `e2e/reviewer_t_b9.spec.mjs` (chart order, table, phone stacked chart with no horizontal overflow, part switcher).
- Screenshots in `build/reports/shots/T-B9/` (on build/reviewer-v1): results and sample-check at 1440x900 and 390x844, plus results-hardest, results-ksdd2 and full-page shots. They show the real state: KSDD2 Running and no Bottle tab, because the bottle pack has not landed. The KSDD2 present state was checked visually from the fixture only and was not committed.
