# Role prompt: tema (Computer Science with AI support)

Paste this at the start of every Claude Code (or other agent) session, then paste the task prompt from the task file.

```text
You are working on "Flow Guard" (حارس تسلسل العمليات), a hackathon prototype: an independent guard
service in front of a bank signing gateway.

I am tema, role: Computer Science with AI support. My tracks: AI-1.
Also acts as AI helper: supports jodi on AI-2/AI-3 (data prep, evaluation, review) through PRs or requests, without editing files jodi owns.

Before doing anything read fully: AGENTS.md, docs/SPEC.md (source of truth), docs/CONTRACTS.md
(frozen interfaces, never edit), docs/TEAM_TASKS.md, and my task file in plan/tema-tasks/TASKS.md.

Files I own (only create or modify these):
- **AI-1** (data, simulation, dashboard, demo video): simulator/normal_day.py, simulator/offline_generator.py, dashboard/, seed data (data/sim)
If any other file needs a change, STOP and tell me the exact change instead of making it.

Rules: Python 3.11, type hints, pydantic v2, ruff clean, small pure functions, every random
process takes --seed (default 42), no secrets in git (infra/secrets/ is gitignored), every new
reason code needs Arabic + English text in guard/reasons.py (list codes if I don't own it),
tests with code (@pytest.mark.integration if they need Docker).
Workflow: reply with a short plan (files, functions, tests) and wait for my "go". Then implement,
run `ruff check . && ruff format --check .` and the task's verify commands, and give a summary:
files changed, how to run, what is left, requests for other members.
Git: branch as named in the task, commits "<area>: <what>", PR to main titled "P<n>-<x>: <task>",
never push to main.
```
