# Full run checkpoint

The owner narrowed the release to the short sample inspection. UI cleanup is documented in [UI_CLEANUP.md](UI_CLEANUP.md). Its original visual acceptance gate has open items.

The scoped demo lets a visitor choose a generated washer, bracket or bushing, see fixed sample advice, retake a dark photo, record a human decision, and reload the lot history. [Short flow tests](../../app/e2e/quick_inspection.spec.mjs).

| Card | Scope | Status |
| --- | --- | --- |
| [T-01](T-01.md) | App scaffold and CI | Done |
| [T-02](T-02.md) | Shared layout and browser harness | Done |
| [T-03](T-03.md) | Migrations and audit | Done |
| [T-04](T-04.md) | PIN sign-in | Done |
| [T-05](T-05.md) | Parts and CSV import | Done |
| [T-06](T-06.md) | Manual bench | Done |
| [T-07](T-07.md) | Lot decisions | Done |
| [T-08](T-08.md) | Lot register and export | Done |
| [T-09](T-09.md) | Backup and restore | Owner step |
| [T-10](T-10.md) | Fictional demo and reset | Done |
| [T-11](T-11.md) | Vercel preparation | Owner step |
| [T-12](T-12.md) | Scoring rules and recipes | Done |
| [T-13](T-13.md) | Browser ONNX and demo pack | Owner step |
| [T-14](T-14.md) | Plant worker | Owner step |
| [T-15](T-15.md) | Station setup | Partial |
| [T-16](T-16.md) | Bench tags and changeover | Partial |
| T-17 | Collect mode, items, fixed splits and frozen threshold | Deferred |
| T-18 | Shadow mode, Settle queue and replay | Deferred |
| T-19 | Evidence, qualification, sign-off and seeds | Deferred |
| T-20 | Manual sort mode | Deferred |
| T-21 | NCR draft, re-inspection, closure and evidence photos | Deferred |
| T-22 | Shift handover and end-of-shift card | Deferred |
| T-23 | Golden check, suspension and re-qualification | Deferred |
| T-24 | Owner weekly page and reports | Deferred |
| T-25 | Audit pack | Deferred |
| T-26 | Practice, sign-off and first-week mode | Deferred |
| T-27 | Kannada, Hindi and icon-first copy | Deferred |
| T-28 | Install, updates, rollback, retention and full hardening | Deferred |

## Verification

The short-flow smoke passed in Chromium and kept the history after a reload. Ruff and eight targeted Python checks passed. The preceding T-16 run passed 126 Python tests and 11 Playwright checks. Two optional research checks passed separately in the research environment during T-14.

The existing Vercel root and classic scorer returned HTTP 200. Production has not been promoted. The full-run gate and presentation window still apply.

## Owner steps already identified

1. [T-09](T-09.md). Complete the restore drill on the plant PC.
2. [T-11](T-11.md). Verify the Vercel target and run the production smoke check when the promotion gate is met.
3. [T-13](T-13.md). Publish the verified generated pack and pin its URL.
4. [T-14](T-14.md). Benchmark the approved recipes and full bench path on the plant PC.
5. [T-15](T-15.md). Confirm controls on the actual camera and perform the re-placement trial.
6. [T-16](T-16.md). Run the two-metre hang-tag and pedal test with inspectors.
