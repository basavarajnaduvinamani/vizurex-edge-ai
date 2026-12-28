NOW (04:35 IST): first ops/tasks/T-PROD4.md (deploy 716195d), then ops/tasks/T-GITLAB.md (copy branches to UoB GitLab, no force). Owner go given.
NOW (00:30 IST): ops/tasks/T-PROD3.md (deploy e931e92 to production; owner go = pasting this). T-PROD2 is done.
NOW (21:10 IST): ops/tasks/T-PROD2.md (footer credit to production; owner go = pasting this).
NOW (20:55 IST): T-PROD retry per updated step 2 in ops/tasks/T-PROD.md (production build from exact commit 88cd5a9). Owner approved.
NOW (20:06 IST): T-PROD CONFIRMED by owner. Do ops/tasks/T-PROD.md (promote approved 88cd5a9 preview to visurex-demo.vercel.app, public, record rollback).
NOW (19:35 IST): deploy ONE protected preview of latest build/reviewer-v1 (npm run build:ort first), comment URL. T-PROD HOLD.
NOW (18:30 IST): do ops/tasks/T-EXTRA.md (C then D, hard stop 23:00 IST). T-PROD HOLD.
# Queue (only Claude edits this file)
**NOW (15:25 IST): Claude integrated FINAL Accuracy v2 (MVTec 15/15, KSDD2) on build/reviewer-v1 b94119f; 547 pytest + 52 npm + 73 e2e green. Deploy ONE protected preview at b94119f or later (npm run build:ort first), comment URL. Then idle. T-PROD HOLD until owner go.**
**NOW (13:58 IST): preview must be built from build/reviewer-v1 at 1bd92f2 or later (Claude added capture section after your merge e851ef8). If you already deployed an older head, redeploy once. Then remaining 6 MVTec + KSDD2 per RESUME_OWNER1000.md. T-PROD HOLD.**
**NOW (01:25 IST Dec 28, owner GO): do T-ACC (ops/tasks/T-ACC.md, plan ops/ACCURACY_PLAN.md) next. T-PUSH paused. T-PROD on HOLD.**
**PLAN AFTER LIMIT (resume 16:39 IST), hard order: (a) T-B7 preview of latest build head, ~15 min; (b) T-INDUSTRY part 1 ONNX live pack; (c) part 3 KSDD2 sample pack; (d) part 4 breakdown CSVs; (e) part 2 latency; (f) part 5 MPDD smoke (do it, it goes on tomorrow's link); (g) final preview deploy of latest build head and comment URL. OWNER 21:45 IST: freeze is now 03:00 IST Dec 28; skip nothing.  Then T-PUSH.**
**(older) PRIORITY CHANGE 14:20 IST: after T-B7, do ops/tasks/T-INDUSTRY.md parts 1-5, then T-PUSH.**
**(older) PRIORITY CHANGE 11:57 IST: read ops/tasks/T-PRIORITY.md. Order: T-PREVIEW2 -> T-BOTTLE -> T-REFS -> T-KSDD2 -> T-PUSH Part 2.**
**Dec 27 11:40 IST split: Codex does deploys + GPU work (T-PREVIEW1, T-PUSH Part 2, T-KSDD2, then T-B7). Claude builds pages on build/reviewer-v1 (holds the lock). Codex: never commit to build/reviewer-v1 while ops/lock/build-reviewer-v1 names claude.**
| ID | Task file | Status |
|---|---|---|
| T-PREVIEW1 | ops/tasks/T-PREVIEW1.md | DONE |
| T-PREVIEW2 | ops/tasks/T-PREVIEW2.md (Codex; do next, then resume GPU work) | DONE |
| T-BOTTLE | ops/tasks/T-BOTTLE.md (Codex, GPU, ~20 min) | DONE |
| T-REFS | ops/tasks/T-REFS.md (Codex, ~10 min) | DONE |
| T-PREVIEW3 | ops/tasks/T-PREVIEW3.md (Codex, while KSDD2 runs) | DONE |
| T-KSDD2 | ops/tasks/T-KSDD2.md + split answer in ops/tasks/T-KSDD2-CLARIFY.md (Codex, GPU; PRIORITY, finish by 20:00 IST) | DONE |
| T-INDUSTRY | ops/tasks/T-INDUSTRY.md (Codex; PRIORITY, before T-PUSH) | TODO |
| T-B7b | Final protected preview of build/reviewer-v1 at its LATEST head (now 367d584; all T-B9..T-B19 integrated, 518 tests green). Do T-LIVE parts 1-3 first if quick, then deploy; if parity still fails, deploy anyway with live button hidden. Comment URL. | TODO |
| T-CONFIRM | ops/tasks/T-CONFIRM.md | DONE (PASS 188/246, 18/894) |
| T-LIVE | ops/tasks/T-LIVE.md (Codex; PRIORITY NOW, before finishing T-VISA) | TODO |
| T-VISA | ops/tasks/T-VISA.md (Codex; replaces MPDD) | DONE |
| T-ACC | ops/tasks/T-ACC.md (Codex GPU; PRIORITY NOW, owner GO; before T-PUSH) | TODO |
| T-PROD | ops/tasks/T-PROD.md (Codex; ON HOLD until owner CONFIRMS) | HOLD |
| T-PUSH | PAUSED: do T-ACC first (T-ACC supersedes the ensemble search) | PAUSED |
| T-B4 | ops/tasks/T-B4.md (CLAUDE builds; Codex skip) | CLAUDE |
| T-B5 | ops/tasks/T-B5.md (CLAUDE builds; Codex skip) | CLAUDE |
| T-B6 | ops/tasks/T-B6.md (CLAUDE builds; Codex skip) | CLAUDE |
| T-B7 | ops/tasks/T-B7.md (Codex: final preview deploy of build/reviewer-v1 at its LATEST head (run npm run build:ort before stage_vercel.py) + PR; preview only, no production) | TODO |
Done: T-B1, T-ASSETS, T-B2 (Codex); T-B3, T-B8 (Claude).
