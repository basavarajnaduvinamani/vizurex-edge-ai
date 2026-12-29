# T-GITLAB: copy the cited code to the University of Birmingham GitLab (owner said yes, Dec 29 04:29 IST)
Target: https://git.cs.bham.ac.uk/projects-2025-26/bxn577 (the report calls it the copy of record).
Rules: NEVER force-push. NEVER delete anything on GitLab. Never print, paste or commit any token or password. If GitLab asks for sign-in, let the owner sign in himself in the Git credential window.
1. git fetch origin main build/reviewer-v1 exp/2026-12-28-accuracy prereg/2026-12-28-ksdd2 prereg/2026-12-27 exp/2026-12-14-gpu-eval feat/meta-bridge-skeleton (explicit refspecs to refs/remotes/origin/*).
2. Use the existing GitLab remote if configured (git remote -v); otherwise add it as "gitlab" with the URL above. git fetch gitlab.
3. For each branch above: if gitlab/<branch> does not exist, or is an ancestor of origin/<branch>, push origin/<branch>:refs/heads/<branch> (plain push). If gitlab/<branch> has commits not in origin/<branch>, do NOT push that branch; list it in the report.
4. Do NOT push ops/inbox or fix/* branches (internal).
5. Verify: for each pushed branch, gitlab/<branch> == origin/<branch> sha. Confirm commits 88cd5a9, e3df2d1, da58145, bf4c170, 716195d exist on GitLab (git branch -r --contains).
6. Write ops/reports/T-GITLAB.md (branch, old sha, new sha, pushed/skipped) and comment "[codex] T-GITLAB DONE" or "T-GITLAB PARTIAL <skipped branches>". Lean mode.
