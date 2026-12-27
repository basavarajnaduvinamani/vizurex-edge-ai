# T-PROD (ON HOLD: owner will decide after click-through): put the final build live at 06:00 IST
At 06:00 IST Dec 28 (not before), promote the latest green protected preview of build/reviewer-v1 (after T-LIVE and T-CONFIRM are integrated, or without them if they are not ready by 05:30) to production at https://visurex-demo.vercel.app.
- Before promoting: all suites green on that commit; record the current production deployment URL in ops/reports/T-PROD.md as the rollback target.
- Production must be PUBLIC (no Vercel protection) so the professor can open it; previews may stay protected.
- After: open /, /try, /results, /evidence, /sampling, /model, /sources on production, confirm 200 and no old-look page, screenshot, comment "[codex] T-PROD DONE <url>". If anything fails, roll back to the recorded deployment immediately and report.
Claude may push small fixes until 03:00 IST; after that only critical fixes.

STATUS: ON HOLD (owner changed mind 00:44 IST). Do NOT promote until this file says CONFIRMED.
OWNER 02:20 IST: ONE launch only, after T-ACC results are on the site and owner clicks through (~08:30 IST). Not at 06:00.
