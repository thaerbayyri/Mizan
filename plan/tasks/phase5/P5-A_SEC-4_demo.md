# P5-A · Demo Script & `make demo`

| | |
| --- | --- |
| **Responsible Member** | SEC-4 (Thaer) |
| **Phase** | 5: Demo (November 24) |
| **Gate** | — (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `sec4/demo` |
| **Depends On** | G4 |

---

## 1. Before You Start

- [ ] **Gate G4** verified and recorded in `docs/GATES.md`. Requirements are in `docs/BUILD_SEQUENCE.md`.
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b sec4/demo
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P5-A: Demo Script & make demo`. Include the agent summary and any requests for other members in the description.

## 3. Prompt

```text
You are working on "Flow Guard", a hackathon prototype: an independent
guard service in front of a bank signing gateway that only allows signing when the payment
went through every approval step in order, comes from a trusted service running an approved
image, is within velocity limits, and does not look anomalous.

Before doing anything, read these files fully:
- docs/SPEC.md          (full technical specification — the source of truth)
- docs/CONTRACTS.md     (frozen interfaces between teams — never change them)
- docs/TEAM_TASKS.md    (who owns which file)

Rules:
1. Only create or modify the files listed under "Files you own" in my task. If you need a change
   in a file owned by someone else, STOP and tell me exactly what change is needed instead of
   making it. You may read any file.
2. Never change docs/CONTRACTS.md. If the contract seems wrong, stop and explain why.
3. Python 3.11, type hints everywhere, pydantic v2, small pure functions for rules, ruff clean.
4. Every random process takes --seed (default 42) and is deterministic.
5. Never commit secrets: keys and certs go to infra/secrets/ (gitignored).
6. Every new reason code gets Arabic and English text in guard/reasons.py — if you don't own that
   file, list the codes you need in your final summary.
7. Write tests together with the code. Tests must not require Docker unless marked
   @pytest.mark.integration.
8. First reply with a short plan (files, functions, tests) and wait for my "go".
   After implementing: run `ruff check . && ruff format --check .` and the tests listed under
   "Verify", fix failures, then give me a summary with: files changed, how to run, what is
   left, and any request for other team members.
9. Commit in small logical commits. Message format: "<area>: <what>". Do not push to main.

---
MY TASK:

Task (SEC-4, files you own: scripts/demo.py, docs/DEMO.md, Makefile target demo):

1. scripts/demo.py: an interactive, step-by-step runner for the 3-minute live demo; each step waits
   for Enter and prints what the presenter should say:
   step 1: reset state (clean ledger/audit/breaker), start normal traffic, open dashboard;
   step 2: legacy mode, launch the Binance replay for 45 s — loss counter climbs;
   step 3: stop, switch to guarded mode, relaunch the identical replay — first request BLOCK
           with "Untrusted source", then multi-channel FREEZE, loss stays ~0;
   step 4: show audit chain verify OK, then show the scenario/metrics table from results/metrics.md.
   Each step must be idempotent and finish in < 10 s of setup time. Ctrl-C safely stops everything.
2. docs/DEMO.md: the exact script (who speaks, what to click, what number appears), timings,
   recovery steps if something fails (switch to backup video at docs/demo.mp4),
   and the expected judge questions with answers from docs/SPEC.md.

Verify: run make demo end to end twice, timing each step.
```

## 4. Verification (Run It Yourself)

```bash
run make demo end to end twice, timing each step.
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- **P5-B** · Backup Video Recording (AI-1)

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
