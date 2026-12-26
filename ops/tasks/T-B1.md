# T-B1: results.json generator + source-key test (safe start)
**Branch:** create `build/reviewer-v1` from `origin/main` (see BUILD_INDEX). **Depends on:** nothing.

## Goal
One file, `results.json`, is the only source of every number on the reviewer pages. Every entry carries the path of its source file and the commit it came from. A test fails the build if a reviewer page shows a number that does not come from this file.

## Files
1. **Bring the source files in** (read-only copies, unchanged):
   - `git checkout origin/exp/2026-12-27-probe -- experiments/2026-12-27-probe/PROBE_RESULTS.md experiments/2026-12-27-probe/per_seed.csv`
   - `git checkout origin/prereg/2026-12-27 -- experiments/2026-12-27-probe/PREREG.md`
   - Confirmatory result: search `git ls-tree -r --name-only` on `origin/prereg/2026-12-27` and every `origin/exp/*` branch for `CONFIRM*`, `PREREG_RESULT*` or `confirmatory*`. If you find one, check it out the same way. If not, record `"prereg.status": "pending"`.
2. **Create `app/scripts/build_results_json.py`** (stdlib only, deterministic, sorted keys, no timestamps except the source commit dates). It reads:
   - `docs/sprint/S2_RESULTS/summary.json`: `macro`, row `group=all, method=dinov2_vits14, k=8` → `mvtec.macro_auroc_k8` (0.9559… shown as 0.956), plus its `ci95`. From `category_results` or `S2_RESULTS.md`: screw `dinov2_vits14` k=8 → `screw.auroc_k8` (0.83) and screw `patchcore_wrn50` k=8 → `screw.patchcore_auroc_k8` (0.63).
   - `experiments/2026-12-27-probe/per_seed.csv`: `ViT-S-14-448` k=16, mean over seeds 0-2 → `probe.screw_auroc_vits448_k16` (0.94), tagged `"label": "exploratory, post-hoc threshold"`. Also the test counts `screw.test_good` = 41 and `screw.test_defective` = 119. Read these from the CSV or the probe text and assert them.
   - `experiments/2026-12-27-probe/PREREG.md` and `git log`: `prereg.commit` = `bf4c170` (full sha too), `prereg.committed_utc`, `prereg.status` (`pending` / `pass` / `miss`), and, only if a confirmatory file exists, recall X/119 and FA Z/41 with their bounds.
   - `docs/platform/release_manifest.json`: `model.encoder_bytes` (86619987), `model.encoder_sha8` (sha256 of `dinov2-vits14.onnx`, first 8 characters).
   - Computed values (`"source": "computed:clopper_pearson_upper_one_sided_95"` plus the inputs): upper bounds for 0/41, 1/41 and 2/41 (7.0%, 11.1%, 14.6%) and the observed rates (0.0%, 2.4%, 4.9%). Use an exact beta quantile written in pure Python (bisection on the binomial CDF). Assert 0/41 → 0.0705±0.0005.
   - Rule constants (`"source": "rule:REVAMP_PLAN v7.2 §8b (1F-16, 1F-17)"`): `evidence.assist_defective` = 29, `evidence.assist_good` = 59.
   - Each entry: `{"value": <raw>, "display": "<string as shown>", "source": "<repo path or rule/computed id>", "source_commit": "<sha of the file at build time>", "n": "<sample size text if any>", "label": "published|exploratory|computed|rule"}`.
   - Writes `app/visurex_app/reviewer/results.json` (this folder is inside `app/`, so `stage_vercel.py` ships it) and prints a short table.
3. **Create `app/visurex_app/reviewer/__init__.py`** with `load_results()` (lru-cached) and a Jinja macro file `app/visurex_app/templates/reviewer/_num.html`: `num(key)` renders `<data value="{{ r.value }}" data-src="{{ key }}">{{ r.display }}</data>` and raises an error if the key is missing.
4. **Create `app/tests/test_reviewer_numbers.py`:**
   - (a) The generator reruns on a clean checkout and gives byte-identical output (`git diff --exit-code` on results.json).
   - (b) Every entry has a non-empty `source`. Every repo-path source exists. `display` matches `value` after rounding.
   - (c) **Page scan:** for each reviewer route in `REVIEWER_ROUTES = ["/", "/results", "/sample-check", "/evidence"]` that returns 200 (routes not built yet are skipped with a reason), render with TestClient. Remove `<data data-src>` elements after checking that each key exists in results.json and that the rendered text equals its `display`. Remove `<script>`, `<style>`, attributes, and elements marked `data-ui-ordinal` (tour step numbers such as "2 of 4" and "Step 3"). Then assert that **no digit remains** in the visible text. Show the offending snippet on failure.
   - (d) Expected values: 0.956, 0.83, 0.63 and `bf4c170` are present.

## Acceptance
C1-C3, C5 (no shots yet: no pages). Run the generator twice: there is no diff the second time. The report pastes the generated key table.

## Cut-line
None. This card must land first. If S2 parsing fails, mark BLOCKED. Do not type numbers by hand.
