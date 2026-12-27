# T-B6 — DONE (claude)

Commit on build/reviewer-v1: 44ebaa5.

## Site rules (`app/tests/test_site_rules.py`, 31 checks, all green)
The test renders `/`, `/results`, `/sample-check` and `/evidence`. It also scans `templates/reviewer/**`, `static/reviewer*`, `static/demo/mvtec_screw/*.json`, `reviewer/results.json` and `reviewer/checks.json`.

| Rule | Result |
|---|---|
| Plant / company / real person names: hashed 1-3 word windows over visible text and markup, plus `pilot\s*\d` and `plant name` | PASS |
| Fictional demo people (seed USERS) absent from the four pages | PASS |
| Glasses (`glasses`, `meta ray`, `smart glasses`, `wearable`) on pages and in files | PASS |
| Claims (`proven`, `guarantee`, `99%`, `1% false`, `<=/≤ 5%`, ms/fps next to a digit, accuracy + percent) outside `data-claims="not"` | PASS |
| `<img>` only from /static/demo/mvtec_screw/ or SVG (no real-screw photos) | PASS |
| No links to /classic or /sample-check/classic | PASS |
| Labels: MVTec licence line wherever MVTec images or numbers appear; landing "not built"; Try it "precomputed" + "Latency: not yet measured" | PASS |
| Owner change: no "this week" / "real plant screws" on any page (Path to factory data = KolektorSDD2 Queued; partner parts January; plant pilot January–March, checked on /results) | PASS |

Denylist: 20 hashes added via `app/scripts/add_denylist.py` (prints nothing). The plain list is in the untracked `app/tests/fixtures/.denylist.local`, which is git-ignored.
Note for Claude: a plant name already appears in plain text in a public experiments PREREG file (not a reviewer page; not changed here).

## Smoke
- `e2e/reviewer_tour.spec.mjs`: cold context at 390x844 and 1440x900, then keyboard-only (Tab + Enter). Landing → Results (0.956, 0.83, bf4c170) → Try it (tag, heatmap and stamp within 2 s, no .onnx request) → Evidence (29, 59, Manual) → Enter as reviewer → Bench "Demo data, fictional factory" → Lot book → Register; Finish → `/`. PASS.
- Full Playwright suite: 16/16 passed. Four legacy specs had been failing since T-B3, because `/` became the reviewer overview; they now go to /welcome (spec-only fix).
- `landing_budget.mjs T-B6`: LCP 2034 ms, 142,281 bytes, PASS (local).
- axe-core 4 (Playwright injection) at both sizes: 0 violations on all four pages. Faint-grey text on Try it and Evidence failed contrast and now uses the muted grey.

Tests: pytest 181 passed, 2 skipped. Node static 25/25. Source-key test green.
Final shots: build/reports/shots/T-B6/{overview,results,sample-check,evidence,bench}_{1440x900,390x844,390_full}.png plus the landing reduced-motion and 2.5 s shots. Compare (mock-up | build): compare/{landing,results,tryit,evidence}_compare_{1440x900,390x844}.png (Bench has no mock-up).

deploy: Codex T-B7
