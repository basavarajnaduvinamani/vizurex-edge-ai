# Reviewer link build index (Dec 28)

Spec: `REVAMP_PLAN.md` v7.2 §8b and §17, `SCOPE_SPLIT.md` A, `REVIEWER_TOUR.md`, `DESIGN_RULES.md`, `design/MLOPS_PRODUCT.md` §1 and §3 (planning folder, read-only).
Visual spec: `design/mockups/final/B2_landing.html`, `B2_results.html`, `B2_tryit.html`, `B2_evidence.html`, plus the matching `*_1440x900.png` and `*_390x844.png`. Reproduce them closely. The copy shown in the mock-ups is the approved wording.
A copy of the four mock-ups (HTML plus 1440x900 and 390x844 PNGs) is at `ops/tasks/mockups/` on `ops/inbox`. Read them with `git show origin/ops/inbox:ops/tasks/mockups/<file>`. If they are missing, mark the card BLOCKED.

## Order (sequential, one branch, one PR at the end)
| # | Card | What | Needs | Cut-line |
|---|---|---|---|---|
| 1 | T-B1 | `results.json` generator + number/source-key test | - | safe start |
| 2 | T-B2 | Reviewer shell: `reviewer.css`, layout, nav + tour stepper, "Enter as reviewer", screenshot + Lighthouse tooling | T-B1 | - |
| 3 | T-B3 | Landing `/` + Results & method `/results`, then an interim Vercel PREVIEW | T-B2 | **Dec 27 12:00** |
| 4 | T-B4 | Try-it `/sample-check` reads the demo pack (precomputed first, click to run live) | T-B3, T-ASSETS | **Dec 27 18:00** |
| 5 | T-B5 | Evidence `/evidence` + landing animation + phone pass | T-B4 (or its fallback) | animation is the first cut |
| 6 | T-B6 | Site-rule check, full smoke, Lighthouse, final shots | T-B5 | **Dec 27 22:00 freeze** |
| 7 | T-B7 | Final deploy to a Vercel PREVIEW (never production), open the one PR, report the preview URL | T-B6 | before 22:00 |

## Common rules (every card)
- **Branch:** `build/reviewer-v1`. T-B1 creates it from **`origin/main`** (`git fetch origin && git switch -c build/reviewer-v1 origin/main`). Local `main` is stale and has no `app/`, so do not branch from it. Every later card: `git switch build/reviewer-v1 && git pull --ff-only`. Push after each card. Do not open a PR until T-B7.
- **Commits:** as the owner (default git identity), small commits, **no `Co-Authored-By` or other trailer lines**.
- **Never deploy to production.** No `vercel --prod`, no `vercel promote`, no alias to `visurex-demo.vercel.app`. Preview deploys happen only in T-B3 (interim) and T-B7.
- **Hosted app = `app/main.py`** (demo mode, mounted at `/` by `visurex_app/main.py`). Reviewer routes go there, through a new router `app/visurex_app/routes/reviewer.py` that is included **before** the catch-all `@app.get("/{screen}")`. Do not change plant-mode routing.
- **Styles:** all reviewer styles go in the new `app/visurex_app/static/reviewer.css`. Do **not** edit `tokens.css`, `app.css`, `hang-tag.css` or any template that existing pages use, except for the single edit to `page.html` that T-B2 allows. CSP is `style-src 'self'; script-src 'self'`, so pages use no inline `<style>`, `style=""` or inline `<script>`. JS goes in `static/reviewer/*.mjs`.
- **Fonts:** keep the mock-ups' Barlow (it is part of the approved look). Decode the base64 `@font-face` data in the mock-ups into files `app/visurex_app/static/fonts/barlow-*.woff2` (Barlow is SIL OFL 1.1; add the OFL licence text as `static/fonts/BARLOW_OFL.txt`) and reference them with `url(/static/fonts/...)` in reviewer.css. Do not substitute another family.
- **Numbers:** every number on a reviewer page goes through the `num()` macro from T-B1 and comes from `results.json`. Typing a figure straight into a template fails the test.
- **Site rules:** no plant name, pilot numbers or person names; no glasses (Meta or smart); no real-screw photos; no latency number; no "proven <= 5%" or 1% claim. Fictional demo people stay inside Bench and Lot book only.
- **Acceptance for every card:** (C1) `cd app && python -m pytest -q` is green. The existing 127 tests still pass, and the report records the total count. (C2) `node --test static-tests/*.test.mjs` is green. (C3) The source-key test (`app/tests/test_reviewer_numbers.py`) is green. (C4) Screenshots of every route the card touched, at 1440x900 and 390x844, are committed under `build/reports/shots/<CARD-ID>/` using `app/scripts/reviewer_shots.mjs`. (C5) A report goes to `ops/reports/<CARD-ID>.md` on `ops/inbox` with the commits, test counts, the shot list and anything skipped.
- **Unclear or blocked:** mark the card BLOCKED in `ops/QUEUE.md` with the question, then move on only if the next card does not depend on it.

## Queue lines (Claude adds these to `ops/QUEUE.md` after T-ASSETS)
| T-B1 | ops/tasks/T-B1.md | TODO |
| T-B2 | ops/tasks/T-B2.md | TODO |
| T-B3 | ops/tasks/T-B3.md | TODO |
| T-B4 | ops/tasks/T-B4.md | TODO |
| T-B5 | ops/tasks/T-B5.md | TODO |
| T-B6 | ops/tasks/T-B6.md | TODO |
| T-B7 | ops/tasks/T-B7.md | TODO |
Note: T-B4 needs T-ASSETS DONE. If T-ASSETS is still running when T-B4 comes up, Codex may run T-B5 steps 1 and 3 first, then come back.
