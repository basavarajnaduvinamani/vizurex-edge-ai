# Queue (only Claude edits this file)
**Dec 27 11:40 IST split: Codex does deploys + GPU work (T-PREVIEW1, T-PUSH Part 2, T-KSDD2, then T-B7). Claude builds pages on build/reviewer-v1 (holds the lock). Codex: never commit to build/reviewer-v1 while ops/lock/build-reviewer-v1 names claude.**
| ID | Task file | Status |
|---|---|---|
| T-PREVIEW1 | ops/tasks/T-PREVIEW1.md (Codex; do first) | TODO |
| T-PREVIEW2 | ops/tasks/T-PREVIEW2.md (Codex; do next, then resume GPU work) | TODO |
| T-PUSH | experiments/2026-12-27-push/TASK.md, Part 2 only (Part 1 done), with ops/tasks/T-PUSH-CLARIFY.md (Codex, GPU) | TODO |
| T-KSDD2 | ops/tasks/T-KSDD2.md + split answer in ops/tasks/T-KSDD2-CLARIFY.md (Codex, GPU) | TODO |
| T-B4 | ops/tasks/T-B4.md (CLAUDE builds; Codex skip) | CLAUDE |
| T-B5 | ops/tasks/T-B5.md (CLAUDE builds; Codex skip) | CLAUDE |
| T-B6 | ops/tasks/T-B6.md (CLAUDE builds; Codex skip) | CLAUDE |
| T-B7 | ops/tasks/T-B7.md (Codex: final preview deploy + PR, only after T-B6 status is DONE) | TODO |
Done: T-B1, T-ASSETS, T-B2 (Codex); T-B3, T-B8 (Claude).
