# T-B6: Site-rule check, smoke test, final shots (before the 22:00 freeze)
**Branch:** `build/reviewer-v1`. **Depends on:** T-B5.

## Goal
Make the reviewer link's rules checks that fail the build instead of things to remember. Then prove that the whole tour works end to end.

## Files
1. **`app/tests/test_site_rules.py`** (new). It renders `/`, `/results`, `/sample-check` and `/evidence`, and also scans `templates/reviewer/**`, `static/reviewer*`, `static/demo/mvtec_screw/*.json` and `reviewer/results.json`. It **fails** on any of these:
   - **Plant or company names:** this repo is public, so the denylist must not spell the names out. Store it as `app/tests/fixtures/site_denylist.sha256`: one sha256 per line of a lower-cased word or 2-3 word phrase. The test lower-cases the visible text, splits it into words, hashes every 1-, 2- and 3-word window and fails on any match. Build the list with a small helper, `app/scripts/add_denylist.py "<name>"`, that prints nothing back. Seed it with the plant, company and real person names you find in `RESUME_FACTS*`, `07_build_walmart.md`, `docs/sprint/S6_*` (the plant name, company names, real person names including the professor). Also add the plain regexes `pilot\s*\d` and `plant name`. Keep the plain word list only in the untracked file `app/tests/fixtures/.denylist.local`, and add that path to `.gitignore`.
   - **Person names:** the fictional demo names in `app/seed.py` `USERS` (Ananya, Meera, Dev, Kiran, Asha) and the professor (by hash, as above). These are allowed only on Bench and Lot book pages, never on the four reviewer pages.
   - **Glasses:** `glasses`, `meta ray`, `smart glasses`, `wearable`.
   - **Claims:** `proven`, `guarantee`, `99%`, `1% false`, `<= 5%` / `≤ 5%` unless inside the "We do not claim" box (`data-claims="not"`), `ms` or `fps` next to a digit (no latency), `accuracy` followed by a percent.
   - **Images:** any `<img>` on a reviewer page whose `src` is outside `/static/demo/mvtec_screw/` and the SVG icons. **No real-screw photos.**
   - **Links:** any link from the reviewer pages to `/classic`.
   - **Labels:** every page from the page list has the licence line "MVTec AD (CC BY-NC-SA 4.0)" where MVTec images or numbers appear. The landing has "not built". Try-it has "precomputed" and "Latency: not yet measured".
2. **`app/e2e/reviewer_tour.spec.mjs`** (new): a cold context at 390x844 and again at 1440x900. Landing → "Start the 5-minute review" → Results (find 0.956, 0.83, `bf4c170`) → Next → Try-it (tag + heatmap + stamp visible within 2 s, no network request ending `.onnx`) → Next → Evidence (29, 59, Manual) → Finish. Then the extension: Enter as reviewer → Bench shows "Demo data, fictional factory" → Open Lot book → Register opens. Run it with keyboard only once (Tab and Enter).
3. **Smoke run:** start the app locally (`python -m app` or the README command), run the e2e spec and `node scripts/landing_budget.mjs T-B6 http://127.0.0.1:8000/`.
4. **Accessibility pass:** run `npx -y @axe-core/cli` (or the Playwright axe injection) on the four pages. Leave 0 serious or critical issues, and list the rest in the report. Status is never shown by colour alone (§17).

## Acceptance
- C1-C5. **Final shot set:** all four routes plus Bench with the banner, at 1440x900 and 390x844, in `build/reports/shots/T-B6/`, with compare images next to every mock-up.
- The site-rule test, the e2e tour and the Lighthouse budget are green. The report lists each rule and its result, and how many denylist hashes were added (never the names).

## Cut-line
**22:00 Dec 27 code freeze.** After T-B6 only fixes for red tests may land. If a rule test fails at 21:30, delete the offending content instead of rewording it, then go to T-B7.
