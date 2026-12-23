# P3-C · Evaluation & Scenario Tests 6, 9 & 10

| | |
| --- | --- |
| **Responsible Member** | AI-3 |
| **Phase** | 3: AI Integration (November 22, 14:00 to 23:00) |
| **Gate** | G3 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `ai3/eval` |
| **Depends On** | P3-B, P3-E |

---

## 1. Before You Start

- [ ] **P3-B** · Combine Models, Tune Threshold & Connect to Guard (AI-3) is merged into `main`. File: `phase3/P3-B_AI-3_combined-thresholds.md`
- [ ] **P3-E** · Attack Data for Scenarios 6 & 9 (AI-1) is merged into `main`. File: `phase3/P3-E_AI-1_scenario-data.md`
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b ai3/eval
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P3-C: Evaluation & Scenario Tests 6, 9 & 10`. Include the agent summary and any requests for other members in the description.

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

Task (AI-3, files you own: guard/anomaly/evaluate.py, results/ai_eval.md,
tests/scenarios/test_06_smurfing.py, tests/scenarios/test_09_collusion.py (integration part),
tests/scenarios/test_10_normal_day.py):

1. evaluate.py writes results/ai_eval.md: false-positive rate on held-out day_14 (payments held
   because of the model / total), detection for scenario 6 and 9 data from simulator/attacks/
   scenarios.py, score distributions (PNG to docs/figures/), model latency p50/p95.
   Every number must be computed by the script — nothing typed manually.
2. Scenario 06 (integration): smurfing burst through the real guard -> HOLD within the first
   60 s and FREEZE afterwards (breaker + model).
3. Scenario 09 (integration): collusion payments through the real guard -> HOLD with
   UNUSUAL_SEQUENCE and a human-readable factor.
4. Scenario 10: replay day_14 through the decision logic (direct call with real models, breaker
   with fakeredis and simulated clock) -> holds < 0.5% and zero BLOCK/FREEZE.

Verify: python -m guard.anomaly.evaluate && pytest -m scenario -k "06 or 09 or 10"
```

## 4. Verification (Run It Yourself)

```bash
python -m guard.anomaly.evaluate && pytest -m scenario -k "06 or 09 or 10"
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- No task depends directly on this one. Notify lead SEC-4 upon merge.

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
