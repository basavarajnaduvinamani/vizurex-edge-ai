# BLOCKED — Vercel login required

The desktop demo factory is implemented in `app/`. The existing project link
returned `login_required` during noninteractive Vercel project inspection.
Run `vercel login` in the desktop terminal and complete the sign-in. Deployment
and live URL checks are pending. The requested targets are
https://visurex-demo.vercel.app and https://visurex-demo.vercel.app/classic.

## Desktop implementation

- `app/main.py`, `app/db.py`, `app/domain.py`, and `app/seed.py` implement
  the seeded factory, signed role sessions, SQLite records and workflow rules.
- `app/templates/` and `app/static/` provide the mapped screens, generated
  sample photos, inspection tags, flag review, keyboard capture, Excel export,
  print layouts, and the Classic ONNX scoring adapter.
- `app/stage_vercel.py` stages a separate deployment directory with the existing
  project link and the current Classic assets. Run steps are in `app/README.md`.
- `build/DEMO_SCRIPT.md` is the professor walkthrough. The lab and research
  outputs are independent of the fictional sample records.

## Verification

- `python -m pytest -p no:cacheprovider app/test_demo.py -q`: 6 passed.
- Playwright completed the desktop sample flow through the owner weekly page,
  lot hold, sort, draft submission, containment, re-inspection and automatic
  closure, including Excel download and opening Classic Inspect.
- A separate Playwright check ran the WASM encoder and scorer on a generated
  washer image and verified the desktop bench rendered Browser advice and the
  camera photo. Run this check with `VISUREX_TEST_ONNX=1`.
- Screenshot files under `build/reports/shots/demo/` use 1920 × 1080.
  Desktop captures include sign-in, weekly, audit, lead Today, inspector Today,
  settle, handover, station, parts, import, register, lot picker, bench, flag
  check, decision, sort, NCR draft/list/closed, part evidence/suspended/critical,
  About, and browser advice.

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

Review question: should the professor see the optional ONNX path or stay with
the deterministic sample sequence in the ten-minute walkthrough?
