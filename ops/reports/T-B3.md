# T-B3 — DONE (claude takeover)

Branch build/reviewer-v1. Codex's 3de8c20 was built from an earlier mock-up pass and failed 4 tests in a clean clone (results.json not reproducible: the generator wrote the PREREG time with the local time zone). Claude finished the card:

- 07f8bce: generator writes the PREREG time as `2026-12-26 18:02 UTC` in any time zone (deterministic).
- d3648a7: landing `/` and `/results` rebuilt from the FINAL mock-ups (this also covers the T-B8 sync for these two pages).
  - `app/scripts/build_reviewer_css.py` regenerates `static/reviewer.css` from the four mock-up `<style>` blocks, page-scoped (`.rv.pg-<page>`, shared rules once via `:is()`), fonts from `/static/fonts`. Hand-written rules (bench banner, CSP replacements for inline styles, meter width classes) sit after a marker and are kept.
  - Header stepper / footer as drawn in the mock-ups (top tour strip removed).
  - `reviewer/demo_pack.py` reads the six per-sample JSONs; sample cards on /results come from the pack. 768 px WebP copies of the six photos and overlays (11-13 KB each) replace the 550 KB PNGs on pages.
  - "On one scale" marker and label positions computed from results.json (`snum()` tspans, checked by the number test).
  - Claim links built from `source` + `source_commit` (blob URLs with the full sha).
  - Owner change: Path to factory data = 1 Real-production benchmark KolektorSDD2 — Queued; 2 Partner plant parts — January (samples being collected); 3 Plant pilot with piece and lot IDs — January–March. "Running" and "Real plant screws · This week" removed. Test added.
  - PREREG box shows the published Miss with 56/119 (lower bound 39.2%) and 0/41 (upper bound 7.0%), all via num().
  - "Play sequence" button uses `static/reviewer/rig.mjs` (1.1 KB module, CSP-safe); landing test now allows only small `/static/reviewer/*.mjs`.

Tests: pytest 140 passed, 3 skipped (all legacy pass). Node static 25/25. Source-key test green.
Landing budget (local, http://127.0.0.1:8000/): LCP 1957 ms, 140,374 bytes, PASS (uncompressed local server).
deploy: BLOCKED-NEEDS-CODEX (no Vercel credentials in the cloud; interim preview not made).

Shots: build/reports/shots/T-B3/{overview,results}_{1440x900,390x844,390_full}.png; compare (mock-up | build): build/reports/shots/T-B3/compare/{landing,results}_compare_{1440x900,390x844,1440_full}.png.

Differences from mock-up: landing pixel-equal at both folds. Results: path-to-factory copy (owner change); PREREG box shows the Miss result (two lines) instead of "running"; probe source link is per_seed.csv at commit 26d9740 (from results.json) instead of PROBE_RESULTS 9fcfcff; "Threshold…" claim links PREREG.md instead of repo root; extra "Published, not ours" box at the end (card requirement, no numbers). Landing photo is visible above the fold on phone as in the mock-up (card said below the fold; mock-up wins), lazy-loaded WebP, LCP within budget.
