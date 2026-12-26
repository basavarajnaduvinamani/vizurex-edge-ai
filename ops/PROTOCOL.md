# Claude <-> Codex mailbox (no copy-paste needed)

Branch `ops/inbox` is the mailbox. Claude writes tasks; Codex does them and writes reports.

## Codex loop (run until told to stop)
1. `git fetch origin ops/inbox` and read `ops/QUEUE.md` on that branch.
2. Take the first task with status `TODO`. Set it to `DOING`, commit, push to ops/inbox.
3. Do the task exactly as its file says (`ops/tasks/<ID>.md`), on the branch the task names. Commit as the owner, no co-author lines.
4. Write `ops/reports/<ID>.md` (what was done, tables, commits, anything blocked) on ops/inbox, set the task to `DONE` (or `BLOCKED` with the reason), push.
5. If no `TODO` task: run `sleep 300` (5 minutes) in the shell, without thinking or summarising, then go back to step 1. Keep idle turns to the bare git fetch + read. Never invent tasks. Stop only if QUEUE.md says `STOP`.

Rules: never touch production deploys unless the task says so; never use screw test images unless the task says so; if a task is unclear, mark BLOCKED with the question and move on.

## Rules added Dec 27 00:45 IST (workflow review)
- **Status files, not QUEUE.md:** Codex never edits QUEUE.md. It writes status to `ops/status/<ID>` (one line: TODO/DOING/DONE/BLOCKED + short note). A status file overrides the QUEUE.md column. Only Claude edits QUEUE.md. Always `git pull --rebase origin ops/inbox` before every push; retry up to 3 times.
- **Heartbeat:** each loop pass writes the current time to `ops/status/HEARTBEAT` (commit at most once every 30 min). Claude treats a heartbeat older than 45 min as "laptop or Codex down" and tells the owner.
- **Ping Claude:** when a task becomes DONE or BLOCKED, also comment on the draft PR "ops mailbox" (see QUEUE.md header for its number) with `[codex] <ID> <STATUS>`. Do not use @-mentions.
- **Safety:** never commit .env, tokens, keys or Vercel credentials. Never run `vercel --prod`, `vercel promote`, `vercel alias` or anything that changes production. If a command needs a secret you don't have, mark BLOCKED.
- **Owner's laptop:** keep it plugged in with sleep disabled while the loop runs.
