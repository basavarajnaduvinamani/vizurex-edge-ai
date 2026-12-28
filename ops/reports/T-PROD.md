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
