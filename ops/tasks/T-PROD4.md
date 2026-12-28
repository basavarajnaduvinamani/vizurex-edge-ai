# T-PROD4: owner-approved review fixes to production (owner said yes, Dec 29 04:29 IST; pasting this = go)
Deploy build/reviewer-v1 at 716195d (fast-forward of the live e931e92; review items: 3,811 wording, Pre-registered chips, safety/fail rules, AD2 status, CTA, README). No model/result changes.
1. Record the current production deployment (dpl_2fpUCPoZ42sTbW1C6H3UkZrLoT2S) in ops/reports/T-PROD.md as rollback.
2. git checkout 716195d; npm run build:ort; vercel deploy --prod (same project/settings). Public.
3. Wait until the public alias serves the new build, then check unauthenticated: 9 routes 200; home shows "3,811" and "Try it on MVTec screws", not "4,057" and not "Missed by"; /evidence shows "Safety-critical checks never enter Assisting"; footer credits present.
4. Comment "[codex] T-PROD4 DONE <url> rollback=<url>". On any failure roll back immediately. Lean mode.
