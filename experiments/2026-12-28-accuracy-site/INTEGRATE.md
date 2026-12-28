# Accuracy v2 on the reviewer site
1. Commit the real file at `experiments/2026-12-28-accuracy/results/phaseB_results.json` (never the fake `app/tests/fixtures/accuracy_v2/` one).
2. `python app/scripts/build_results_json.py` from the repo root: it recomputes every count, Clopper-Pearson bound and macro AUROC and stops with `accuracy v2: ...` on any mismatch.
3. Commit the regenerated `app/visurex_app/reviewer/results.json`, then run the generator again: it must leave no diff (determinism test).
4. Run the tests (`cd app; python -m pytest -q tests; npm test; npx playwright test --trace off`); /results, /, /model and /sources then show Accuracy v2.
