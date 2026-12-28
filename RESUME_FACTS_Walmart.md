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
