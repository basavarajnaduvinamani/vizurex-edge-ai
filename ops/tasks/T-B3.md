# T-B3: Landing `/` and Results & method `/results` (+ interim PREVIEW for the 12:00 cut-line)
**Branch:** `build/reviewer-v1`. **Depends on:** T-B2.

## Goal
Tour steps 1 and 2. A reviewer can say what VisureX does and that real-part results are not in yet. They can find 0.956 with screw 0.83 / 0.63 beside it, the threshold rule, the claims box, the "published, not ours" box, and the PREREG status with `bf4c170`.

## Files
1. **`templates/reviewer/landing.html`**: copy the body markup of `B2_landing.html` and convert it to Jinja on `reviewer/base.html`:
   - Hero, "Real today / Not yet" line, "Start the 5-minute review" → `/results`.
   - **Photo slot:** if `static/demo/mvtec_screw/` exists (T-ASSETS), show the pack's defective thread sample with its heatmap overlay (`loading="lazy"`, below the fold on phone; never the LCP element). Otherwise keep the labelled placeholder.
   - Model stamp line from the pack manifest via `num()` keys (add the pack keys to the generator in T-B4. Until then, render the stamp row only if those keys exist).
   - **Bench strip:** in this card, the **static** 5-step strip ("Illustration of the planned rig" label, V1-V4 states as drawn, V3 "Look here: thread"). Animation comes in T-B5.
   - Real / Planned / Not built cards. The dimmed conveyor panel says "Where we are going (not built)".
   - The 4-step review list, marked `data-ui-ordinal`.
   - **Optional extension link** in the footer: "Optional: open the demo bench (10 min)" as a form posting to `/reviewer/enter`.
2. **`templates/reviewer/results.html`** from `B2_results.html`:
   - "We claim / We do not claim" box. Every claim line shows its source key and links to its file at the commit in `source_commit` (the GitHub blob URL is built from `source` + `source_commit`; never typed).
   - PREREG card: status from `prereg.status`. Pending → "Pre-registered, pending" + `bf4c170` + commit time. Pass/miss → the §7a sentence with X/119, its lower bound and Z/41 with its upper bound, all through `num()`.
   - Three result cards: screw baseline 0.83 (with PatchCore 0.63 beside it), macro 0.956, and the exploratory 0.94 labelled "Not a claim, post-hoc threshold". Screw comes first, as in the mock-up (D#7).
   - "On one scale" SVG: marker positions come from results.json values, computed in the template, not hard-coded.
   - "What 41 good images can show" table from the computed CP entries.
   - "Why screw is weak" and "Method in four steps".
   - **"Published, not ours" box** (§8b): if the plan has literature numbers you can source to a repo file, add them as results.json entries with `label: "literature"`. Otherwise show the box with the text "No published comparison is shown until it is sourced" and no numbers.
   - The footer licence line.
3. **`routes/reviewer.py`:** `GET /` now renders the landing and `GET /results` the results page. The old home stays reachable for the demo app at `/welcome` (it already exists; check `test_demo.py` still passes, and if a test needs the old `/`, change only the route it requests, with a comment).
4. **Tests:** extend `test_reviewer_numbers.py`; the page scan now covers `/` and `/results`. Add `test_reviewer_pages.py`, which checks that:
   - 0.956, 0.83, 0.63 and `bf4c170` appear on `/results`, with 0.83 before 0.956 in document order;
   - the "We do not claim" lines exist;
   - "not built" appears on `/`;
   - `/` loads no `.onnx`, `ort` or `.mjs` above 10 KB and no `<img>` above the fold.

## Acceptance
- C1-C5. Shots of `/` and `/results` at 1440x900 and 390x844, put **next to the mock-up PNGs** in `build/reports/shots/T-B3/compare/` (mock-up | build, side by side, made with Playwright or ImageMagick). The report lists every visible difference from the mock-up.
- `node scripts/landing_budget.mjs T-B3 http://127.0.0.1:8000/` passes locally (LCP <= 3.0 s, <= 150 KB).
- **Interim PREVIEW (cut-line gate):**
  - `python app/stage_vercel.py --name reviewer-b3`, then `cd artifacts/reviewer-b3 && vercel deploy --yes` (**no `--prod`**).
  - Run `landing_budget.mjs` against the preview URL.
  - Put the preview URL and Lighthouse numbers in the report.
  - If `stage_vercel.py` is missing classic assets, report BLOCKED with the exact message. Do not edit the production project settings.

## Cut-line
**Dec 27 12:00:** landing and results must be live on a Vercel PREVIEW. If they are not, mark the card DONE with "CUT: old look" as the first line of its report, and drop the new look:
- keep the routes and `results.json`;
- render the same content with the old `base.html` + `tokens.css` (`templates/reviewer/plain_*.html`);
- note it in the report so that Claude can tell the owner.
