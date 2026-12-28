# T-PROD2: owner-approved footer credit update to production (owner pastes this task = go)
Change since live 88cd5a9: one commit 7f7a1ed on build/reviewer-v1 (footer credit line: author name, IIT Madras roll number, UoB student ID). No number or model changes.
1. Record the current production deployment (dpl_2Ev1G4pgTbAbnDJYfQvw3JyFxp6Y) in ops/reports/T-PROD.md as rollback.
2. git checkout 7f7a1ed; npm run build:ort; vercel deploy --prod (same project/settings as T-PROD). Public.
3. Check unauthenticated: the 9 routes return 200; footer shows "Built by Basavaraj A Naduvinamani"; home still shows 94.0% and Model v2.
4. Comment "[codex] T-PROD2 DONE <url> rollback=<url>". On any failure roll back immediately. Lean mode.
