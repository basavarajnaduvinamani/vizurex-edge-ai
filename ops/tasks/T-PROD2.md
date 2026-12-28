# T-PROD2: owner-approved site update to production (owner pasting this task = go)
Changes since live 88cd5a9, all on build/reviewer-v1, deploy commit e931e92: footer credits (author, IDs, guides); home leads with what VisureX catches; "Built on a laptop, path toward 100%" section; misses reframed; which-model-is-where labels; earlier baseline moved under history; source links fixed; README/PREREG_2027.md. No model or result changes.
1. Record the current production deployment (dpl_2Ev1G4pgTbAbnDJYfQvw3JyFxp6Y) in ops/reports/T-PROD.md as rollback.
2. git checkout e931e92; npm run build:ort; vercel deploy --prod (same project/settings as T-PROD). Public.
3. Check unauthenticated: the 9 routes (/, /results, /try?step=1, /try?step=5, /evidence, /sampling, /model, /sources, /healthz) return 200; home shows "94.0%", "What it catches" and "path toward 100%"; home does NOT contain "Missed by"; footer shows "Built by Basavaraj A Naduvinamani" and "Under the guidance of".
4. Comment "[codex] T-PROD2 DONE <url> rollback=<url>". On any failure roll back immediately. Lean mode.
