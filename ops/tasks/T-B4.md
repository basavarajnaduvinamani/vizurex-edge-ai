# T-B4: Try-it `/sample-check` (precomputed first, live run on click)
**Branch:** `build/reviewer-v1`. **Depends on:** T-B3 and **T-ASSETS** (assets at `app/visurex_app/static/demo/mvtec_screw/`). Read `ops/reports/T-ASSETS.md` first for the pack format.

## Goal
Tour step 3. On an MVTec screw sample the reviewer gets, at once and with no download:
- a tag ("Look here: <region>" or "Looks normal");
- a "where to look" heatmap;
- score vs threshold;
- the model stamp (sha8, recipe, date).

"Run live in your browser (87 MB)" is optional. It loads the encoder WebGPU → WASM, shows progress, and falls back to the precomputed result on any failure.

## Files
1. **Pack reader `app/visurex_app/reviewer/demo_pack.py`:** read the pack JSON that T-ASSETS wrote (for example `static/demo/mvtec_screw/pack.json` or `manifest.json`; use the name its report gives).
   - Normalise it to: `model_sha256`, `recipe_version`, `recipe` (backbone, px, k), `date`, `commit`, and `samples[]` with `id, label, image, heatmap, score, threshold, tag, region`.
   - Check that each image file's sha256 matches the pack, if the pack lists hashes. A mismatch makes the page show "Demo pack failed its hash check" and no result.
   - If the pack is missing, the page shows the labelled placeholder and the "Demo pack pending" state. Never use the washer stub on the reviewer page.
2. **Generator:** add the pack to `app/scripts/build_results_json.py`:
   - keys `tryit.<sample>.score`, `.threshold`, `.flagged`, and `model.pack_sha8`, `model.recipe_k`, `model.recipe_px`, `model.pack_date`;
   - source = the pack JSON path + commit.
   - Regenerate `results.json`. The T-B1 test stays green.
3. **`templates/reviewer/tryit.html`** from `B2_tryit.html`:
   - sample picker (radio buttons, keyboard friendly; the default is the first defective sample);
   - Image / Heatmap toggle (heatmap image over the photo, inferno legend Low–High);
   - result card with the tag and the line "VisureX advises; the inspector decides";
   - "Evidence for this result" (score, threshold, flagged, n references), all through `num()`;
   - the model stamp card.
   - **The stamp text comes from the pack, never from the mock-up copy.** The mock-up shows "exploratory k=16, 448 px". If the pack is L0 (224 px, k=8), the page must say L0. If the pack is not L0, add a visible "Exploratory model, not the claimed baseline" label (DR1) and flag it at the top of the report for Claude.
   - "Latency: not yet measured". No speed number anywhere.
   - Without JS the page still shows the selected precomputed sample (server-rendered `?sample=` links).
4. **`static/reviewer/tryit.mjs`** (new):
   - switching samples and the heatmap without a reload;
   - the "Run live" button reuses the existing `static/scorer.mjs` / onnxruntime-web 1.21.0 path (`app/package.json`, `scripts/copy_ort.mjs`): WebGPU first, then WASM, with a byte progress bar;
   - after a live run it POSTs to the existing `/sample-score` (sha and recipe checks unchanged) and shows "Live result" beside the precomputed one;
   - any error or a run over 120 s → "Live run did not finish; showing the precomputed result".
   - Load nothing large until the button is clicked.
5. **Route:** `GET /sample-check` in `routes/reviewer.py` renders `tryit.html`. Keep the old page reachable at `/sample-check?engine=stub` locally, so that `test_browser_score.py` and the e2e spec still pass. If a test needs the old template, give it `/sample-check/classic` (unlinked).
6. **Tests:** `test_reviewer_tryit.py`, which checks that:
   - the page renders with a fixture pack and shows the tag, heatmap `<img>`, sha8 and recipe;
   - there is no `.onnx` request before the click (no `<link rel=preload>` and no eager script fetch);
   - a hash-mismatch fixture shows the error state;
   - a missing pack shows "pending".
   
   Also add one Playwright spec, `e2e/reviewer_tryit.spec.mjs`: the precomputed result is visible within 2 s on a cold load.

## Acceptance
- C1-C5. Shots of `/sample-check` with the heatmap on and off, at 1440x900 and 390x844, plus the compare images next to `B2_tryit_*.png`.
- Record one live run (WebGPU or WASM, which one, pass or fail) in the report. **Quote no latency.**

## Cut-line
**Dec 27 18:00:** if the precomputed path is not working, make Try-it a **static fallback**:
- a page with the pack's still images (photo + heatmap + stamp as images) or a short demo video (`static/demo/mvtec_screw/tryit.mp4`, under 3 MB, if T-ASSETS made one);
- remove the "Run live" button;
- start the report with "CUT: static try-it".

If precomputed works but live fails, ship it with live hidden behind the "Run live" failure message. That is not a cut.
