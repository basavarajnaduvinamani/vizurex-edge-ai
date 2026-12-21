# FULL RUN: implement the whole plan (after UI_CLEANUP is pushed)
Source of truth: build/FINAL_PLAN.md (the 97/97/96 plan), build/BUILD_PLAN.md, build/DESIGN_SYSTEM.md, build/UI_CLEANUP.md (its rules override older look notes), build/tasks/T-01..T-28.md.

## Important differences from the task cards
- The demo sprint already built a working app in `app/` (FastAPI + Jinja + SQLite, seed, roles, bench, lots, NCR). **Continue from it. Do not restart from scratch.** For each card, map it onto the existing code; refactor toward the card's structure (e.g. `app/visurex_app/settings.py`, ScoringEngine interface, plant/demo mode) only where the card needs it.
- Demo hosting is **Vercel at https://visurex-demo.vercel.app** (old demo at /classic), not Render / vrsl. Where a card says Render or visualx.demo.vrsl.in, use Vercel instead.
- **No deploy between 10:00 AM and 12:30 PM IST Mon 21 Dec** (owner is presenting the live demo). Work on build/v1 locally; deploy only after 12:30 PM and only if all tests pass.

## How to run
1. Do T-01..T-28 in order. Skip cards (or parts) already done by the sprint, but still add their exit tests and confirm they pass.
2. Per card: implement, add the card's exit tests, run pytest + Playwright, screenshots (1920x1080 and 390x844 for phone screens), the clutter test from UI_CLEANUP, write build/reports/T-XX.md (what was built, tests, screenshots, gaps), commit "T-XX: <title>" as the owner (no AI/co-author lines), push build/v1.
3. Owner-only steps: T-11 hosting/domain, T-13 demo pack release upload, T-14 GPU timing on the GTX 1650, T-15 camera, T-16 2 m readability test with inspectors, T-27 Kannada/Hindi language review, T-09 and T-28 drills. Do every code part of these; for the physical/human step add a `skip` marker with the reason, list exact owner steps at the top of the report, and continue to the next card. Do not stop the run for them.
4. If genuinely stuck on a code card: write BLOCKED in its report with the exact error, commit, and move on to the next card that does not depend on it.
5. Never invent data or results. Sample data stays labelled. No real plant names, people or numbers.
6. At the end: build/reports/FULL_RUN.md = table of all 28 cards (done / partial / owner step / blocked), test totals, list of owner steps in order, and the live URL check. Push build/v1.
