# T-B1 — DONE

Branch build/reviewer-v1, commits 26d9740 and 29d1488.

Python checks: 130 passed, 6 skipped. All 127 existing tests passed. Four skips are reviewer routes that have not been built yet, and two are existing optional tests.
Node static checks: 25 passed. Generator rerun produced byte-identical output and a clean git diff.
No reviewer pages changed, so this card requires no screenshots. Confirmatory files were searched across every origin/exp branch and origin/prereg/2026-12-27 and none was found. prereg.status is pending.

| Key | Display | Source |
|---|---|---|
| evidence.assist_defective | 29 | rule:REVAMP_PLAN v7.2 §8b (1F-16, 1F-17) |
| evidence.assist_good | 59 | rule:REVAMP_PLAN v7.2 §8b (1F-16, 1F-17) |
| fa.0_of_41_observed | 0.0% | computed:observed_rate |
| fa.0_of_41_upper95 | 7.0% | computed:clopper_pearson_upper_one_sided_95 |
| fa.1_of_41_observed | 2.4% | computed:observed_rate |
| fa.1_of_41_upper95 | 11.1% | computed:clopper_pearson_upper_one_sided_95 |
| fa.2_of_41_observed | 4.9% | computed:observed_rate |
| fa.2_of_41_upper95 | 14.6% | computed:clopper_pearson_upper_one_sided_95 |
| model.encoder_bytes | 86619987 | docs/platform/release_manifest.json |
| model.encoder_sha8 | 11058928 | docs/platform/release_manifest.json |
| mvtec.macro_auroc_k8 | 0.956 | docs/sprint/S2_RESULTS/summary.json |
| prereg.commit | bf4c170 | experiments/2026-12-27-probe/PREREG.md |
| prereg.committed_utc | 2026-12-26T18:02:16Z | experiments/2026-12-27-probe/PREREG.md |
| prereg.status | Pending | experiments/2026-12-27-probe/PREREG.md |
| probe.screw_auroc_vits448_k16 | 0.94 | experiments/2026-12-27-probe/per_seed.csv |
| screw.auroc_k8 | 0.83 | docs/sprint/S2_RESULTS/summary.json |
| screw.patchcore_auroc_k8 | 0.63 | docs/sprint/S2_RESULTS/summary.json |
| screw.test_defective | 119 | experiments/2026-12-27-probe/per_seed.csv |
| screw.test_good | 41 | experiments/2026-12-27-probe/per_seed.csv |
