# T-PREVIEW1: deploy build/reviewer-v1 to a Vercel PREVIEW now (12:00 cut-line)
Do NOT edit code on build/reviewer-v1 (Claude holds the build lock and is building Try-it/Evidence there). Only read it.
1. git fetch origin build/reviewer-v1 && git checkout --detach origin/build/reviewer-v1
2. Follow the deploy steps in ops/tasks/T-B3.md "Interim PREVIEW": `python app/stage_vercel.py --name reviewer-b3`, then `cd artifacts/reviewer-b3 && vercel deploy --yes`. NEVER `--prod`, `promote` or `alias`.
3. Run `node scripts/landing_budget.mjs T-PREVIEW1 <preview URL>` if it exists.
4. Open the preview URL / and /results in a browser, take 1440x900 screenshots, commit them to ops/reports/shots/T-PREVIEW1/ on ops/inbox.
5. Report: preview URL, commit deployed, Lighthouse numbers, anything broken. If stage_vercel.py fails, report the exact error.
