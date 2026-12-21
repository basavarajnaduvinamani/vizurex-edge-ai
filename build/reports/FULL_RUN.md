# Full run checkpoint

Work is on `build/v1`. This is an interim checkpoint. UI cleanup is documented in [UI_CLEANUP.md](UI_CLEANUP.md). Its visual acceptance gate has open items.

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
| T-17 | Collect mode and fixed splits | Not started |
| T-18 | Shadow and settling | Not started |
| T-19 | Qualification and sign-off | Not started |
| T-20 | Sort and NCR | Not started |
| T-21 | Re-inspection and closure | Not started |
| T-22 | Critical controls and evidence | Not started |
| T-23 | Golden check, seed and practice | Not started |
| T-24 | Operational reports | Not started |
| T-25 | Audit pack | Not started |
| T-26 | Handover and evidence management | Not started |
| T-27 | Local language review | Not started |
| T-28 | Operational drills | Not started |

## Verification

The latest local run passed 126 Python tests and skipped two optional research checks in the default environment. Those two passed separately under the research environment during T-14. Eleven Playwright checks and the desktop and mobile fixed walkthroughs passed. Hosted CI passed after the Ubuntu pin at T-12. Later pushes have their own CI runs.

The existing Vercel root and classic scorer returned HTTP 200. Production has not been promoted. The full-run gate and presentation window still apply.

## Owner steps already identified

1. [T-09](T-09.md). Complete the restore drill on the plant PC.
2. [T-11](T-11.md). Verify the Vercel target and run the production smoke check when the promotion gate is met.
3. [T-13](T-13.md). Publish the verified generated pack and pin its URL.
4. [T-14](T-14.md). Benchmark the approved recipes and full bench path on the plant PC.
5. [T-15](T-15.md). Confirm controls on the actual camera and perform the re-placement trial.
6. [T-16](T-16.md). Run the two-metre hang-tag and pedal test with inspectors.
