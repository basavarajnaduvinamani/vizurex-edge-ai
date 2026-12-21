# Codex standing rules (read before every task)
- Claude plans and reviews; you (Codex) build. Work ONLY on branch `build/v1` (create from `build/kit`). Never push to main.
- New app code lives in `app/`. Do not modify research code (src/, results/, experiments/) except where a task says so.
- Commit as the owner (existing git config). NO "Co-Authored-By" or AI/Claude/Codex lines in commits.
- Follow build/DESIGN_SYSTEM.md (tokens, hang tag, plain sentence-case copy, no emoji, no gradients).
- One task at a time. Run its tests. Take Playwright screenshots at 1920x1080 and 390x844 into build/reports/shots/<task>/.
- When done: write build/reports/<TASK>.md = what you built, files, test output summary, screenshot list, anything you could not do, questions for Claude. Commit + push. Then stop.
- If blocked: write the report with BLOCKED at the top and stop. Never invent data or results. Sample data must be labelled "Sample data".
