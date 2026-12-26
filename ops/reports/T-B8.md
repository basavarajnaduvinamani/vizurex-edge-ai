# T-B8 — DONE (claude)

Commit on build/reviewer-v1: d3648a7 (sync, made together with T-B3) and the compare-shot commit after it.

How the sync works now: `app/scripts/build_reviewer_css.py <mockup dir>` regenerates the generated part of `static/reviewer.css` from the four FINAL mock-ups (b0524bb). Each page's mock-up CSS is scoped to `.rv.pg-<page>`, so every page keeps its mock-up cascade exactly; templates are ports of the mock-up markup with numbers through num()/snum(). Inline `style=""` in the mock-ups became classes (CSP).

Checked against the final mock-ups:
- Landing: hero, rig strip (labels without step numbers, countersunk line drawings, "Play sequence"), "How a factory sets up a part" 5-step flow, Real/Planned cards, single "Later: moving line" section, 5-minute review list, footer licence. Pixel diff vs mock-up: 5 px at 1440x900, 1 px at 390x844, <0.01% full page.
- Results: title, result-card row directly under it, Lab-vs-factory block, claims ledger, scale plot, 41-good table, six real MVTec samples with real scores incl. 3 misses, method. Only the deliberate differences listed in ops/reports/T-B3.md.
- Phone 390x844: no horizontal scroll on / and /results (scrollWidth 390); header nav collapses as drawn. Only inline text links are under 44 px (inline links are exempt).
- Try it and Evidence did not exist yet; they are built straight from the final mock-ups in T-B4 / T-B5 with their own compare shots, and T-B6 re-shoots all four.

Tests: pytest 140 passed, 3 skipped; node static 25/25.
Shots (mock-up | build): build/reports/shots/T-B8/{landing,results}_compare_{1440x900,390x844,1440_full,390_full}.png.
Not matched: none beyond the T-B3 list (owner's path-to-factory copy, PREREG Miss state, extra "Published, not ours" box).
