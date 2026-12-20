# VisureX desktop demo

The demo factory is live at [visurex-demo.vercel.app](https://visurex-demo.vercel.app).
The older single-photo demo is at [/classic](https://visurex-demo.vercel.app/classic).
Production deployment `dpl_EZMdszfaXCKH2WLKpvLL6GrdV7VB` serves both routes.

The first upload inherited the project's static preset and returned a 404.
The upload package now selects FastAPI per deployment, serves Classic assets
from the static public directory, and sets the Classic base URL. The final deployment also uses a
deployment-specific cookie signing key. The sandbox SQLite workspace is
disposable and can reset when Vercel replaces a function instance.

## Desktop implementation

- `app/main.py`, `app/db.py`, `app/domain.py`, and `app/seed.py` implement
  the seeded factory, signed role sessions, SQLite records and workflow rules.
- `app/templates/` and `app/static/` provide the mapped screens, generated
  sample photos, inspection tags, flag review, keyboard capture, Excel export
  and print layouts. Each demo role has a short description, the footer sits
  at the bottom on short pages, and NCRs show labelled counts and status history.
- `app/stage_vercel.py` stages a separate deployment directory with the existing
  project link and the current Classic assets. Run steps are in `app/README.md`.
- `build/DEMO_SCRIPT.md` is the professor walkthrough. The lab and research
  outputs are independent of the fictional sample records.

## Verification

- `python -m pytest -p no:cacheprovider app/test_demo.py -q`: 6 passed.
- Playwright completed the desktop sample flow through the owner weekly page,
  lot hold, sort, draft submission, containment, re-inspection and automatic
  closure, including Excel download and opening Classic Inspect.
- The desktop bench now follows the fixed sample sequence. Photo scoring and
  the existing ONNX model remain on Classic.
- Live Playwright verified the role descriptions, footer position, the
  `115 Good · 4 Defect · 1 Unsure` sample, the four NCR history entries,
  and fixed sample bench advice. It opened Classic Inspect and ran the generated
  normal washer through the live ONNX model. The page reported **OK**.
- Screenshot files under `build/reports/shots/demo/` use 1920 × 1080.
  Desktop captures include sign-in, weekly, audit, lead Today, inspector Today,
  settle, handover, station, parts, import, register, lot picker, bench, flag
  check, decision, sort, NCR draft/list/closed, part evidence/suspended/critical,
  and About. The earlier browser-advice screenshot is historical.

![Live sign-in](shots/demo/live-final-home.png)

![Live fixed sample bench](shots/demo/live-final-bench.png)

![Live NCR history](shots/demo/live-final-ncr.png)

![Live Classic ONNX result](shots/demo/live-final-classic-result.png)

## Scope and Claude handoff

Desktop is the walkthrough target. Use the 1920 × 1080 sign-in, bench and closed
NCR screenshots when reporting the workflow. The detailed plant box rollout in
FINAL_PLAN still has its own task cards. In this sprint, practice sign-off and
station checks are seeded records. The demo takes sort totals and offers a CSV
paste import. Full production practice and station setup modes, hardware input
qualification, and the complete design-system QA checklist remain outstanding.
The co-grader reference repository could not be opened through the web tool.
The app follows the signed-session, SQLite and server-rendered template pattern
described in the sprint and final plan.

Use the deterministic sample sequence in the ten-minute walkthrough. Open
Classic separately for a photo check.
