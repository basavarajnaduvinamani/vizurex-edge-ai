# DEMO SPRINT (urgent): professor walkthrough on Mon 21 Dec, 11:30 AM IST
Goal: a working, pre-seeded VisureX demo (like Second Read's demo sign-in) that shows the whole flow end to end. Read build/FINAL_PLAN.md sections "Day in the life", 2-7 first; build/DESIGN_SYSTEM.md for the look. This sprint replaces T-01..T-12 for now; keep code clean so the task cards can continue from it.

## Stack (keep it fast)
FastAPI + Jinja + htmx + SQLite in `app/` (copy the co-grader web layer pattern from github.com/basavarajnaduvinamani/DA7016_Auto_Assessment_System: db/migrate, signed-cookie session, templates, exports). Run: `python -m app serve` on http://localhost:8000. Scoring in the browser: reuse deploy/onboarding ONNX encoder + core.mjs (freezeCalibration, verdict, qualityFromGray). If the ONNX model is missing, fall back to precomputed sample verdicts stored with the seed data, and show "Sample verdict" on screen.

## Demo sign-in (no PIN needed in demo)
Landing page "Try the demo": one tile per role, clicking signs in as that person: Owner, QA lead, Senior inspector, Inspector (2 inspectors). Banner on every page: "Demo factory with sample data. Results are illustrative, not tested on real parts." A "Reset demo" button (owner only) restores the seed.

## Seeded demo factory: "Demo Precision Components" (fictional)
- 1 plant, 1 bench station (profile: camera serial, light, jig; last golden check passed today; re-placement test passed).
- Users with roles exactly as FINAL_PLAN §2 (incl. permissions: inspectors cannot decide failed lots or edit recipes; lead cannot approve own recipe; owner co-signs).
- Parts (6), each with sub-properties: checks (defect type, method camera/by-eye/gauge, critical flag), views (template, mask, jig), limit samples (accept/reject photos), drawings (stored doc placeholder), plan (n, Ac or 100%), status:
  1. Flat washer W-12: Assisting (evidence 31/29 defective, 64/59 good, bounds shown, signed by lead + owner)
  2. Mounting bracket B-40: Shadowing (evidence 17/29 defective, 41/59 good)
  3. Bushing S-08: Collecting (8 reference, 6/10 calibration)
  4. Hex nut M8: Suspended (reason: golden check failed after light change)
  5. Brake caliper pin P-3 (critical): Manual only, banner "Check fully"
  6. Spring clip C-2: Manual (not suitable for camera)
  Plus CSV import screen showing the other parts as Manual.
- Lots in the register (grade-sheet view), last 7 days, ~15 rows: accepted lots; one lot HELD awaiting lead; one FAILED lot -> sorted (Good/Defect/Unsure counts) -> NCR raised (fields marked "suggested" until confirmed) -> rework re-inspection lot decided -> NCR CLOSED; one open NCR with containment action pending; one "entered after" paper lot.
- Settle queue with 4 disagreements (cap "4 of 15"), waiting tray with 1 piece.
- Handover record from yesterday's shift. Practice results (sign-off per part) for inspectors.
- Images: use real photos only from MVTec AD screw/metal_nut style if available locally with CC BY-NC-SA attribution on an About page; otherwise generated part images (reuse deploy/public_demo washer drawing). Label them "Sample image".

## Screens that must work (FINAL_PLAN §4)
Sign in/demo tiles, Today (per role), Bench (Lot mode: scan/choose lot card -> "Check 32, allow 1" -> per piece tag Looks normal / Look here / Retake -> flag check overlay -> Defect / Okay (second tap) / Not sure -> strip), Lot decision (blocked while flags unconfirmed or waiting tray not empty; reject needs lead), Lot register + Excel export, Parts + Part card tabs (Checks, Views, Limit samples, Drawings, Evidence with bars and bounds, Lots), Station, NCR (draft from failed lot via ncrFromInspection logic ported to Python; states draft -> open -> containment -> closed only when linked re-inspection lot decided), Settle queue, Handover, Reports (owner weekly page printable, audit pack via print CSS).

## Walkthrough script
Also write build/DEMO_SCRIPT.md: a 10-minute click-by-click walkthrough for the professor (Owner Monday page -> QA lead Today -> Inspector runs a lot on W-12 with one flag -> lot fails -> lead sends to sort -> NCR drafted -> show closed NCR example -> Part card evidence for Shadowing part -> Suspended part reason -> critical part "Check fully").

## Done means
Runs locally from a clean clone with one command (document in app/README.md). pytest: test_seed_loads, test_roles_permissions, test_lot_rule, test_decision_blocked_until_flags_confirmed, test_ncr_closes_on_reinspection. Playwright: demo walkthrough script passes; screenshots of every screen. If time remains: deploy to Render free (render.yaml), report the onrender.com URL. Report: build/reports/DEMO.md. Push branch build/v1.

## Deploy to the owner's live link: https://visurex-demo.vercel.app (required)
1. This is the owner's existing Vercel project. Keep the current single-photo demo reachable at /classic (do not delete it); the new demo factory becomes the home page.
2. Deploy with the Vercel CLI logged in on this laptop. FastAPI runs as a Vercel Python function; SQLite lives in /tmp and is rebuilt from the seed on each cold start (fine for a demo; show "Demo resets automatically"). Serve the ONNX model and static files from the same project (or the existing deploy/onboarding assets). If Python functions hit Vercel size/time limits, report it and fall back to precomputed sample verdicts.
3. If a login or setting change is needed, STOP and ask the owner in one short message with exact steps; never guess credentials.
4. Verify the live URL shows the demo sign-in tiles and /classic still works; add both URLs and screenshots to build/reports/DEMO.md.
