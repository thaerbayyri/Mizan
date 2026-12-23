# P2-H · Train Isolation Forest & Baselines File

| | |
| --- | --- |
| **Responsible Member** | AI-3 |
| **Phase** | 2: Attack & Deterministic Guard (November 21 night to November 22 14:00) |
| **Gate** | G2 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `ai3/iforest-real` |
| **Depends On** | P1-F (simulated data) |

---

## 1. Before You Start

- [ ] **P1-F** · Simulated Days Generator (AI-1) is merged into `main`. File: `phase1/P1-F_AI-1_offline-generator.md`
- [ ] Note: P1-F (simulated data)
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b ai3/iforest-real
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P2-H: Train Isolation Forest & Baselines File`. Include the agent summary and any requests for other members in the description.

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

Task (AI-3, files you own: guard/anomaly/iforest.py, guard/anomaly/baselines.py,
guard/anomaly/train_iforest.py, tests/unit/test_baselines.py):

1. train_iforest.py --data data/sim --train 1-12 --out guard/anomaly/models: per-minute features
   per service from days 1–12, fit IForestModel, save models/iforest.joblib and the training
   p99 per feature (for top_factors).
2. baselines.py: compute baselines.json exactly per the JSON Schema in docs/CONTRACTS.md from
   days 1–12: per channel and global, per Amman hour 0–23, 60 s windows: count_mean, count_std,
   sum_mean, sum_std (business days only; include zero-activity minutes in the statistics).
   Validate the output against the schema before writing guard/anomaly/models/baselines.json.
3. Notify SEC-3 (in your summary) when baselines.json is ready, with the path and an example
   threshold for swift at 10:00 = sum_mean + 4*sum_std.

Tests: schema validation; zero-activity hours handled; baselines deterministic.

Verify: python guard/anomaly/train_iforest.py --data data/sim && python -m guard.anomaly.baselines --data data/sim
        pytest tests/unit/test_baselines.py
```

## 4. Verification (Run It Yourself)

```bash
python guard/anomaly/train_iforest.py --data data/sim && python -m guard.anomaly.baselines --data data/sim
        pytest tests/unit/test_baselines.py
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- **P3-B** · Combine Models, Tune Threshold & Connect to Guard (AI-3)
- **P3-D** · Dynamic Breaker Thresholds & Scenario 7 (SEC-3)

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
