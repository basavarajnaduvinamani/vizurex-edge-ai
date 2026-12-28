# T-PROD production promotion

Status: DOING

Approved source: 88cd5a99a7b8ad26da3c656539c78922a25ccb42.
Approved deployment: https://visurex-onboarding-erujcj7lw-basavarajnaduvinamani34-1831.vercel.app
Approved deployment ID: dpl_FphH1fqPt6KfmrVp9kw7Wh4iSuQ5.

ROLLBACK: https://visurex-onboarding-90o5xpdgq-basavarajnaduvinamani34-1831.vercel.app
Rollback deployment ID: dpl_3hJszA6GDyBwfCr9oc1cCPqC29ac.
Resolved before promotion using vercel inspect https://visurex-demo.vercel.app; alias points to this Ready production deployment.

No rebuild or source change is authorized by this task. Live verification follows promotion.

## Outcome: BLOCKED

The exact-artifact promotion gate failed. No approved production release was completed.

- Vercel CLI `vercel promote <approved-preview> --yes` created a different production-target deployment, dpl_A78Y9rJxcGQrJ6rcDrEG7iJRZk6z, at https://visurex-onboarding-bx848pasz-basavarajnaduvinamani34-1831.vercel.app. It was not assigned to the public domain. It was not accepted as the approved artifact.
- Immediately requested rollback to the recorded deployment. Vercel returned 422 because that deployment was already current production.
- Cancellation of the newly created deployment returned 400; subsequent inspection showed Ready, with no aliases.
- Direct POST /v10/projects/prj_rvl3p9NecLYDV7QaqSC2e94qbYAg/promote/dpl_FphH1fqPt6KfmrVp9kw7Wh4iSuQ5 returned 422: only production-target deployments can be promoted; the approved deployment is a preview. Vercel requires a new production deployment for this transition.
- Final inspection confirms https://visurex-demo.vercel.app still points to dpl_3hJszA6GDyBwfCr9oc1cCPqC29ac (the recorded rollback).
- No source changes, protection changes, or branch merges. No newer source was deployed.
- New-version page verification and screenshot were not performed because the approved deployment was not promoted. Do not claim T-PROD DONE.

Strongest result: rollback recorded and existing public deployment preserved.
Weakest gap: exact preview-to-production promotion rejected by Vercel.
Next action: owner must choose whether to allow the production rebuild of the approved source; not performed as a successful release here.

## Owner-approved retry
Updated step 2 explicitly permits a new production build from exact source 88cd5a99a7b8ad26da3c656539c78922a25ccb42. Rollback rechecked before retry: https://visurex-onboarding-90o5xpdgq-basavarajnaduvinamani34-1831.vercel.app (dpl_3hJszA6GDyBwfCr9oc1cCPqC29ac). Build with --skip-domain, verify candidate content before assigning production domains.

## Retry outcome: DONE

Live: https://visurex-demo.vercel.app
Production deployment: https://visurex-onboarding-dgif7h7mx-basavarajnaduvinamani34-1831.vercel.app
Deployment ID: dpl_2Ev1G4pgTbAbnDJYfQvw3JyFxp6Y.
Exact source: 88cd5a99a7b8ad26da3c656539c78922a25ccb42 (detached worktree verified before build).
ROLLBACK remains: https://visurex-onboarding-90o5xpdgq-basavarajnaduvinamani34-1831.vercel.app

Execution: npm --prefix app run build:ort; python app/stage_vercel.py --name prod-approved-88cd5a9; vercel deploy --prod --skip-domain --yes (same linked project). Candidate home and results content checked using authenticated Vercel curl before promotion. HTML tags were stripped for visible-text assertions (Model and v2 are separated by a span).

Set project ssoProtection.deploymentType to prod_deployment_urls_and_all_previews: production domains public, preview/deployment URLs remain protected. Promoted the Ready production-target deployment through POST /v10/projects/<project>/promote/<deployment>. No source edits, newer commit, or branch merges.

Unauthenticated checks: all 9 routes HTTP 200: /, /results, /try?step=1, /try?step=5, /evidence, /sampling, /model, /sources, /healthz. Home contains 94.0% and Model v2; results contains What we tested. Source: T-PROD-checks.json.

Headless Chrome home check: visible expected text, no page errors. Screenshot visually reviewed; new home renders with screw image and current results. Source: T-PROD-browser.json and shots/T-PROD/home.png. Final vercel inspect resolves the public alias to dpl_2Ev1G4pgTbAbnDJYfQvw3JyFxp6Y.

Strongest result: approved exact-source production build public; all required route gates pass.
Weakest gap: this is a release smoke check, not new full functional or hardware validation.
Next upgrade: none in this task; retain rollback for recovery.

## T-PROD2: footer credit release
Status: DOING. Owner-approved source c4143cd.
ROLLBACK: https://visurex-onboarding-dgif7h7mx-basavarajnaduvinamani34-1831.vercel.app
Rollback deployment ID: dpl_2Ev1G4pgTbAbnDJYfQvw3JyFxp6Y.
The previous T-PROD rollback remains historical; this is the rollback target for T-PROD2.

### T-PROD2 outcome: DONE

Exact source: c4143cd5bd352d83272f4d5e90f7422f64665e34.
Live URL: https://visurex-demo.vercel.app
Deployment: https://visurex-onboarding-rgjpyxgoz-basavarajnaduvinamani34-1831.vercel.app
Deployment ID: dpl_EZ54pRq7Cyu2qjJLxqasW2M5hKCf.
ROLLBACK: https://visurex-onboarding-dgif7h7mx-basavarajnaduvinamani34-1831.vercel.app

Commands: detached checkout c4143cd; npm --prefix app run build:ort; python app/stage_vercel.py --name prod-footer-c4143cd; vercel deploy --prod --yes --scope basavarajnaduvinamani34-1831 --meta approvedSource=c4143cd5bd352d83272f4d5e90f7422f64665e34.

All nine unauthenticated routes returned 200: /, /results, /try?step=1, /try?step=5, /evidence, /sampling, /model, /sources, /healthz. All eight HTML pages contain both footer strings: Built by Basavaraj A Naduvinamani; Under the guidance of. Home retains 94.0% and Model v2. Machine-readable source: T-PROD2-checks.json. Production public. No source/model changes made by Codex and no branch merges. Existing suites not rerun for this deployment-only task.

Strongest result: approved footer source released; nine route gates pass.
Weakest gap: route/content checks do not constitute a full functional regression.
Next upgrade: none requested; keep the rollback deployment available.

## T-PROD3: site update
Status: DOING. Approved source e931e9270d0bb3ba4d8143b2f36cef3e9a804cd0.
ROLLBACK: https://visurex-onboarding-rgjpyxgoz-basavarajnaduvinamani34-1831.vercel.app
Rollback deployment ID: dpl_EZ54pRq7Cyu2qjJLxqasW2M5hKCf. Resolved from the public alias before deployment.
