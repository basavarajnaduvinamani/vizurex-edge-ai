# Claude <-> Codex mailbox (no copy-paste needed)

Branch `ops/inbox` is the mailbox. Claude writes tasks; Codex does them and writes reports.

## Codex loop (run until told to stop)
1. `git fetch origin ops/inbox` and read `ops/QUEUE.md` on that branch.
2. Take the first task with status `TODO`. Set it to `DOING`, commit, push to ops/inbox.
3. Do the task exactly as its file says (`ops/tasks/<ID>.md`), on the branch the task names. Commit as the owner, no co-author lines.
4. Write `ops/reports/<ID>.md` (what was done, tables, commits, anything blocked) on ops/inbox, set the task to `DONE` (or `BLOCKED` with the reason), push.
5. If no `TODO` task: run `sleep 300` (5 minutes) in the shell, without thinking or summarising, then go back to step 1. Keep idle turns to the bare git fetch + read. Never invent tasks. Stop only if QUEUE.md says `STOP`.

Rules: never touch production deploys unless the task says so; never use screw test images unless the task says so; if a task is unclear, mark BLOCKED with the question and move on.
