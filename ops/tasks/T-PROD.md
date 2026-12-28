# T-PROD: CONFIRMED by owner 2026-12-28 20:05 IST — promote the approved preview to production NOW

Owner approved the click-through of https://visurex-onboarding-erujcj7lw-basavarajnaduvinamani34-1831.vercel.app (build/reviewer-v1 88cd5a9) and said: deploy it to the main link.

1. Record the CURRENT production deployment URL of https://visurex-demo.vercel.app in ops/reports/T-PROD.md as the rollback target.
2. UPDATE 20:55 IST (Vercel 422: a preview-target deployment cannot be promoted): build a PRODUCTION deployment from the exact same commit 88cd5a9 (git checkout 88cd5a9 of build/reviewer-v1; npm run build:ort; same project/settings as the approved preview; vercel deploy --prod). Same source as the approved preview counts as the approved artifact. No newer commit. Before aliasing, confirm the new deployment's / contains "94.0%" and "Model v2" and /results contains "What we tested".
3. Production must be PUBLIC (no Vercel protection) so the professor can open it; previews may stay protected.
4. Check unauthenticated: /, /results, /try?step=1, /try?step=5, /evidence, /sampling, /model, /sources, /healthz all 200, home shows "94.0%" and "Model v2", no old-look page. Screenshot home.
5. Comment "[codex] T-PROD DONE <url> rollback=<url>". If anything fails, roll back to the recorded deployment immediately and report.
Lean mode.
