# P3-E · Attack Data for Scenarios 6 & 9

| | |
| --- | --- |
| **Responsible Member** | AI-1 |
| **Phase** | 3: AI Integration (November 22, 14:00 to 23:00) |
| **Gate** | G3 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `ai1/scenario-data` |
| **Depends On** | P1-F |

---

## 1. Before You Start

- [ ] **P1-F** · Simulated Days Generator (AI-1) is merged into `main`. File: `phase1/P1-F_AI-1_offline-generator.md`
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b ai1/scenario-data
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P3-E: Attack Data for Scenarios 6 & 9`. Include the agent summary and any requests for other members in the description.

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

Task (AI-1, files you own: simulator/attacks/scenarios.py, tests/unit/test_scenario_generators.py):

Implement generators used by both offline evaluation and live integration tests:
- smurfing(seed, n_accounts=300, amount_range=(800,1500), minutes=3) -> list of payment specs
  each with a FULL valid approval chain (this attack has valid approvals; only volume is abnormal).
- collusion(seed, n=5) -> payments by a maker/checker pair never seen together in data/seed,
  at 02:30 Asia/Amman, to new beneficiaries, amounts 30,000–45,000 (under dual approval).
- For each: an offline mode returning Events (for evaluate.py) and a live mode that drives the
  real bank services (create/approve/check-limits/submit) with asyncio + httpx.
- grant_permission / change_limit request builders for scenario 08.

Tests: chains valid per state machine rules; collusion pair is not in maker_checker_pairs.json;
deterministic with seed.

Verify: pytest tests/unit/test_scenario_generators.py
```

## 4. Verification (Run It Yourself)

```bash
pytest tests/unit/test_scenario_generators.py
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- **P3-C** · Evaluation & Scenario Tests 6, 9 & 10 (AI-3)

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
