# T-GITLAB: PARTIAL (main preserved)

Target: https://git.cs.bham.ac.uk/projects-2025-26/bxn577

All six eligible branch heads match GitHub. GitLab main was skipped because it contains 67 GitLab-only commits. No force pushes, branch deletion, history rewriting, credential disclosure, or GitLab ops/fix branch pushes. Existing GitLab remote reused.

| Branch | Old GitLab SHA | GitHub SHA | Final GitLab SHA | Outcome | Identical |
|---|---|---|---|---|---|
| main | b7b07acca21238d460830702f36f2c4e59f37f79 | 4b0f7778f9874c5ef379b5715350c8dad78f32fa | b7b07acca21238d460830702f36f2c4e59f37f79 | SKIPPED | no |
| build/reviewer-v1 | absent | 716195db5e8703ea06e7c279daa0f22498e6360f | 716195db5e8703ea06e7c279daa0f22498e6360f | PUSHED_IN_BATCHES | yes |
| exp/2026-12-28-accuracy | absent | a12041f84c80e47e5fadc56061ed455e5f0d5b8c | a12041f84c80e47e5fadc56061ed455e5f0d5b8c | PUSHED | yes |
| prereg/2026-12-28-ksdd2 | absent | cad7b8a8c54953744f6f6d66b8fd8a50616e8339 | cad7b8a8c54953744f6f6d66b8fd8a50616e8339 | PUSHED | yes |
| prereg/2026-12-27 | absent | bf4c170e710c612a015c5bbd699783e401987e2d | bf4c170e710c612a015c5bbd699783e401987e2d | PUSHED | yes |
| exp/2026-12-14-gpu-eval | 4aa508c2bd60d0eb0ccd7e2b8264597e6731207c | 4aa508c2bd60d0eb0ccd7e2b8264597e6731207c | 4aa508c2bd60d0eb0ccd7e2b8264597e6731207c | UNCHANGED | yes |
| feat/meta-bridge-skeleton | db6885df433c9e8390d2ebb930c227ac68efb4e5 | db6885df433c9e8390d2ebb930c227ac68efb4e5 | db6885df433c9e8390d2ebb930c227ac68efb4e5 | UNCHANGED | yes |

## Requested commit presence

Verified after final git fetch gitlab, using git branch -r --contains <commit>.

| Commit | GitLab branches containing commit |
|---|---|
| 88cd5a9 | gitlab/build/reviewer-v1 |
| e3df2d1 | gitlab/exp/2026-12-28-accuracy |
| da58145 | gitlab/prereg/2026-12-28-ksdd2 |
| bf4c170 | gitlab/prereg/2026-12-27, gitlab/prereg/2026-12-28-ksdd2 |
| 716195d | gitlab/build/reviewer-v1 |

## Transfer issue and recovery

The initial reviewer-branch transfer stalled. A bounded retry also stalled. A content-length transport retry exposed GitLab's error: fatal: pack exceeds maximum allowed size (200.00 MiB). The transfer was then split into three ordinary fast-forward pushes to the SAME reviewer branch; each batch was selected with less than 150 MiB of pending raw Git objects. All three batches succeeded, ending at the exact GitHub source. No extra temporary GitLab branches were created. Command-scoped http.postBuffer was used; persistent configuration unchanged.

| Batch commit | Pending raw object bytes | Exit code |
|---|---|---|
| 51cb95bb6446dc4006f7e74bee81a546f90bb8ba | 131360877 | 0 |
| 3411d3101cc9c31576f5065600a94d50bc979db1 | 119071160 | 0 |
| 716195db5e8703ea06e7c279daa0f22498e6360f | 130125467 | 0 |

The 67 GitLab-only main commits and machine-readable branch/push records are preserved in T-GITLAB.json. No attempt was made to reconcile or overwrite main. Origin refs were fetched with the seven explicit refspecs in the task; all other branches were excluded from pushes.

Strongest result: six eligible branch heads identical; all five requested commits exist on GitLab.
Weakest gap: main intentionally remains divergent and unchanged.
Next upgrade: owner decision needed for any separate, non-destructive main reconciliation.
