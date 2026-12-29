# Resume facts: T-PROD

| Fact | Number | Source |
|---|---|---|
| Successful approved production promotions in this task | 0 | ops/reports/T-PROD.md |
| Approved source | 88cd5a99a7b8ad26da3c656539c78922a25ccb42 | ops/reports/T-PREVIEW-88cd5a9.json |

APM: No new release outcome claim.
Pre-doc: No new research claim.
SDE: Recorded a rollback target and preserved the live deployment after a failed exact-artifact promotion gate.

Do not say: promoted approved preview; production checks passed; new version live.

1. Was the approved preview released? No; Vercel rejected direct promotion of a preview-target deployment.
2. Was the previous live site preserved? Yes; final CLI inspection resolved the public alias to the recorded rollback deployment.
3. Was a new deployment created? Yes, the CLI created a separate production-target deployment, which has no public aliases and was not accepted as the approved artifact.

## T-PROD owner-approved retry (supersedes blocked release outcome above)

| Fact | Number / value | Source |
|---|---|---|
| Approved production source | 88cd5a99a7b8ad26da3c656539c78922a25ccb42 | ops/reports/T-PROD.md |
| Required public routes passing HTTP 200 | 9/9 | ops/reports/T-PROD-checks.json |
| Home browser page errors | 0 | ops/reports/T-PROD-browser.json |
| Live URL | https://visurex-demo.vercel.app | ops/reports/T-PROD.md |

APM: Released the approved reviewer demo with public access and a recorded rollback.
Pre-doc: No new research result from deployment.
SDE: Released exact approved source with nine public route checks and a browser screenshot.
Do not say: full functional suite rerun; hardware tested; new model metrics measured.
1. Is the approved version live? Yes; exact source and production deployment recorded in T-PROD.md.
2. What was checked? Nine unauthenticated routes, home/results content and home rendering.
3. What remains outside this release check? Full workflow regression and physical hardware validation.

## T-PROD2: footer release

| Fact | Number / value | Source |
|---|---|---|
| Approved source | c4143cd5bd352d83272f4d5e90f7422f64665e34 | ops/reports/T-PROD.md |
| Public routes passing | 9/9 | ops/reports/T-PROD2-checks.json |
| HTML pages with author and guidance footer | 8/8 | ops/reports/T-PROD2-checks.json |

APM: Released approved project attribution on the public reviewer demo.
Pre-doc: No new experimental claim.
SDE: Deployed exact approved source with public route and footer checks and a recorded rollback.
Do not say: new model improvement; full functional suite rerun; physical-device testing.
1. What changed? Footer credits in owner-approved commit c4143cd.
2. What was checked? Nine public routes, footer strings on eight HTML pages, and existing home markers.
3. How can it be recovered? Roll back to the deployment recorded in T-PROD.md for T-PROD2.

## T-PROD3: site update release

| Fact | Number / value | Source |
|---|---|---|
| Approved source | e931e9270d0bb3ba4d8143b2f36cef3e9a804cd0 | ops/reports/T-PROD.md |
| Final public routes passing | 9/9 | ops/reports/T-PROD3-checks.json |
| HTML pages with footer checks passing | 8/8 | ops/reports/T-PROD3-checks.json |
| Initial failed home gate | 1 | ops/reports/T-PROD3-initial-checks.json |

APM: Released approved reviewer-site copy with a recorded rollback and recovery.
Pre-doc: No new experimental result.
SDE: Released exact approved source and verified all nine public routes after domain resolution.
Do not say: no release issue occurred; new model/result changes; full regression or hardware test rerun.
1. Did the first check pass? No; old home copy was returned and rollback was immediate.
2. What recovered it? Verified candidate directly, re-promoted same build, waited for exact public alias identity, reran all gates.
3. What remains outside these checks? Full workflow regression and physical hardware validation.

## T-PROD4 release facts
| Fact | Number / value | Source |
|---|---|---|
| Approved source | 716195db5e8703ea06e7c279daa0f22498e6360f | ops/reports/T-PROD.md |
| Required public routes passing | 9/9 | ops/reports/T-PROD4-checks.json |
| HTML pages with footer checks | 8/8 | ops/reports/T-PROD4-checks.json |
APM: Released approved reviewer copy and safety rules.
Pre-doc: No new research result.
SDE: Deployed exact approved source with nine public route checks and rollback recorded.
Do not say: model/results changed; full regression or real-device tests run.
1. What source is live? The approved 716195d release, recorded in T-PROD.md.
2. What was verified? Nine public routes and required home, evidence and footer wording.
3. What remains outside scope? Full regression and physical-device validation.


## T-GITLAB: non-destructive university copy
| Fact | Number / value | Source |
|---|---|---|
| Approved branch heads identical across remotes | 6/7 | ops/reports/T-GITLAB.json |
| Requested commits confirmed on GitLab | 5/5 | ops/reports/T-GITLAB.json |
| GitLab-only main commits preserved | 67 | ops/reports/T-GITLAB.json |
| Successful reviewer-branch transfer batches | 3 | ops/reports/T-GITLAB.json |
APM: Preserved the university copy while publishing the eligible project branches.
Pre-doc: Published cited experiment and preregistration branches to the university GitLab; no new result claim.
SDE: Recovered from a GitLab pack-size limit using normal incremental fast-forward pushes and verified remote hashes.
Do not say: main synchronized; full mirror; force-pushed; new model/device results.
1. Does university main match GitHub? No; its 67 unique commits were preserved.
2. What matches? All six other approved branches, and all five requested commits exist on GitLab.
3. How was the pack limit handled? Three smaller fast-forward transfers to the same reviewer branch, ending at the exact GitHub head.
