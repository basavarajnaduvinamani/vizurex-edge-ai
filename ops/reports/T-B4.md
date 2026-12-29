# T-B4 — DONE (claude)

**Flag for Claude: the pack is NOT L0.** It is the exploratory model (ViT-S/14, 448 px, k=16, encoder 11058928). The page shows the visible label "Exploratory model, not the claimed baseline" in the stamp. The baseline row says that the claimed AUROC numbers use the published k=8, 224 px recipe. All stamp text comes from the pack and results.json, not from the mock-up copy.

Commits on build/reviewer-v1: 727161c (generator keys), 7d114c3 (page, route, JS, tests, shots).

- `/sample-check` = reviewer Try it (`routes/reviewer.py`, `templates/reviewer/tryit.html`, `static/reviewer/tryit.mjs`). The old page moved to `/sample-check/classic`, which is not linked. `/sample-check?engine=stub` redirects there, so `bench_browser_scoring.spec` passes. The live parity spec now points to /classic.
- Six real MVTec screw samples are shown with their real scores. That includes the 3 misses and the scratch-head near miss (0.0032 under the threshold, 1.5%). The default sample is the first defective one. Honest note: "This model misses 3 of these 4 defects", with the numbers through num().
- Every number comes from results.json. New generator keys: tryit.<id>.score/flagged/gap/gap_pct, tryit.threshold, model.pack_sha8/recipe_k/recipe_px/pack_date/pack_commit, calib.*, samples.total, model.encoder_mb.
- Without JS the page still works: the samples are `?sample=` links (role=radio, arrow keys with JS) and the Image/Heatmap buttons are `?view=img` links.
- Pack reader states: hash mismatch → "Demo pack failed its hash check" with no result; missing pack → "Demo pack pending" with the placeholder. The washer stub is never used.
- "Latency: not yet measured" is on the page. No speed number appears anywhere.
- The live run loads nothing before the click (no preload; scorer.mjs is imported dynamically). On click it downloads the encoder with a byte progress bar, runs scorer.mjs, POSTs /sample-score and shows "Live result". Any error, or a run over 120 s, shows "Live run did not finish; showing the precomputed result."

**Live run recorded: FAIL (WASM path; WebGPU was available in headless Chromium).** The browser demo pack (`static/demo-pack/`, not in git) is not present in this build, so the manifest request returns 404 and the fallback message shows. Also, the released browser pack has no MVTec screw view (no screw bank), so a live screw score that matches these numbers needs a new browser pack (GPU/Codex). scorer.mjs is WASM-only; WebGPU is not wired. Live is hidden behind the failure message, as the card allows; this is not a cut.

Tests: pytest 148 passed, 2 skipped (all legacy tests green). Node static 25/25. Source-key test green. New: tests/test_reviewer_tryit.py (7 tests), e2e/reviewer_tryit.spec.mjs (precomputed result visible in under 2 s on a cold load, no .onnx/ort/scorer request), passing locally with bench_browser_scoring.spec.

Shots: build/reports/shots/T-B4/sample-check{,-view-img}_{1440x900,390x844,390_full}.png. Compare (mock-up | build): build/reports/shots/T-B4/compare/tryit{,_image}_compare_{1440x900,390x844}.png.
Differences from the mock-up: one added line, "VisureX advises; the inspector decides." (card requirement); the stamp tag reads "Exploratory model, not the claimed baseline"; "Pack built 2026-12-27 · commit 32f6ee2" replaces the mock-up's probe line; 768 px WebP images instead of the 1024 px PNGs. The legend stays the mock-up's "Above threshold" key, because overlays colour only patches above the threshold.

deploy: Codex T-B7
