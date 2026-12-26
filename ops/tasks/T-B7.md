# T-B7: Deploy to a Vercel PREVIEW (never production) and open the one PR
**Branch:** `build/reviewer-v1`. **Depends on:** T-B6 green.

## Goal
Put the reviewer link on a Vercel **preview** URL for the owner's click-through (checkpoint D, Dec 28 02:00-03:00). Open the single PR for Claude to review. Production (`visurex-demo.vercel.app`) is not touched: today's deploy stays as the live site and the rollback. Promotion is a separate owner decision, not part of this card.

## Steps
1. `git pull --ff-only`. Run C1-C3 and the T-B6 e2e spec one last time. Stop if anything is red.
2. Regenerate `results.json` and confirm there is no diff (`git diff --exit-code app/visurex_app/reviewer/results.json`).
3. Stage and deploy the preview:
   ```
   python app/stage_vercel.py --name reviewer-final-<HHMM>
   cd artifacts/reviewer-final-<HHMM>
   vercel deploy --yes          # preview only
   ```
   **Forbidden:** `--prod`, `vercel promote`, `vercel alias`, changing the project's production branch, environment variables or domains. If the CLI asks to link a new project or to deploy to production, answer no and mark BLOCKED.
4. **Check the preview:**
   - `curl -sI <url>/healthz` returns 200;
   - `node app/scripts/landing_budget.mjs T-B7 <url>/` passes (LCP <= 3.0 s, <= 150 KB on Slow 4G mobile, cold);
   - run `npx playwright test e2e/reviewer_tour.spec.mjs` with `BASE_URL=<url>` (add base-URL support to the spec if needed);
   - `node app/scripts/reviewer_shots.mjs T-B7 <url> / /results /sample-check /evidence`.
   - If the preview has Vercel deployment protection, note that the owner must open it signed in, or that Claude must add a share link. **Do not turn protection off.**
5. **Open the PR** `build/reviewer-v1` → `main`. Title: "Reviewer link v1 (Dec 28)". Body:
   - the card list with each card's report link;
   - test counts (existing 127 + new);
   - the Lighthouse numbers (baseline vs preview);
   - the preview URL;
   - every "CUT:" taken;
   - the known differences from the mock-ups.
   
   Do not merge. Claude reviews and merges.
6. **Report `ops/reports/T-B7.md`:** the **first line is the preview URL**, then the deployment id, commit sha, Lighthouse LCP and bytes, the e2e result, shots path, PR link and a "production untouched" line (the output of `vercel ls --prod` or of `curl -s https://visurex-demo.vercel.app/healthz` before and after, showing the same version).

## Acceptance
C1-C5. The preview URL is in the report and in the PR. The production deployment is unchanged (shown in step 6).

## Cut-line
Deploy by **22:00 Dec 27**. If the deploy fails, report BLOCKED with the full CLI output. Claude will then decide on the Dec 28 04:00 "promote last green preview" step, which is never done by this card.
