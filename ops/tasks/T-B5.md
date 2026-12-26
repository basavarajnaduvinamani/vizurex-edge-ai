# T-B5: Evidence `/evidence`, landing animation, phone pass
**Branch:** `build/reviewer-v1`. **Depends on:** T-B4 (or its static fallback).

## Goal
Tour step 4. The reviewer can say what "Assisting" needs (29/29 defective caught, 0/59 good flagged, on one held-out test per check), and sees that every real part is Manual today. Then add the landing bench animation (DR7) and fix the phone layout on all four pages.

## Files
1. **`templates/reviewer/evidence.html`** from `B2_evidence.html`:
   - the "No real part is Assisting yet" header;
   - two requirement cards (29/29, 0/59 via `num("evidence.assist_defective")` and `num("evidence.assist_good")`, with the current state "Not started");
   - "One miss or one false alarm fails";
   - Manual vs Assisting;
   - the per-check status table. The check names (Scratch, Dent, Rust, Burr, Missing plating, Missing thread) are all Manual / Not started. MVTec AD screw is "Benchmark only", linking to `/results`.
   - "Why the bar is this strict" (numbered list, `data-ui-ordinal`);
   - the finish card "You have finished the review" → `/`;
   - under it, the optional extension: "Optional 10-minute extension: try the demo bench and Lot book (fictional factory)", a form posting to `/reviewer/enter`.
   - **Data:** add `reviewer/checks.json`, the check list with status, read by the route. Status and counts are text such as "Not started" and "—", not numbers. Any number added later must be added through results.json.
2. **Landing animation:**
   - In `reviewer.css`, port the mock-up's `@keyframes` for the bench strip (P → V1-V4 "Waiting → Captured, checking → Looks normal / Look here: thread" → the inspector decides). Use CSS only; add no JS.
   - Under `@media (prefers-reduced-motion: reduce)` show the static strip from T-B3.
   - The labels "Illustration of the planned rig" and "Where we are going (not built)" stay visible in every frame. The animation shows no numbers.
   - Animate only `transform` and `opacity` (no layout thrash) so that LCP is unchanged.
3. **Phone pass (390x844):** check all four pages against the `*_390x844.png` mock-ups:
   - no horizontal scroll;
   - tap targets of 44 px or more;
   - the nav collapses as in the mock-up;
   - the tour stepper stays visible;
   - tables scroll inside their card.
4. **Tests:**
   - The page scan covers `/evidence`.
   - `test_reviewer_pages.py` checks that 29/29 and 0/59 render from results.json, that the word "Manual" appears for every real check, and that "Assisting" appears on no real check row.
   - A CSS test (string check) that `reviewer.css` has a `prefers-reduced-motion` block.

## Acceptance
- C1-C5. Shots of all four routes at both sizes (the landing with reduced motion **and** mid-animation at 2.5 s), with compare images next to the mock-ups.
- `landing_budget.mjs` still passes locally.

## Cut-line
The animation is the **first cut** (at 18:00, or whenever this card would run past 20:00). Keep the static strip and write "CUT: animation" in the report. The Evidence page is never cut.
