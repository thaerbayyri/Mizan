# P2-G · Train Markov on Real Data

| | |
| --- | --- |
| **Responsible Member** | AI-2 |
| **Phase** | 2: Attack & Deterministic Guard (November 21 night to November 22 14:00) |
| **Gate** | G2 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `ai2/markov-real` |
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
git checkout -b ai2/markov-real
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P2-G: Train Markov on Real Data`. Include the agent summary and any requests for other members in the description.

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

Task (AI-2, files you own: guard/anomaly/markov.py, guard/anomaly/train_markov.py,
results/markov_eval.md, tests/unit/test_markov.py):

1. train_markov.py --data data/sim --train 1-12 --calib 13 --out guard/anomaly/models:
   builds TokenContext (known maker/checker pairs and known beneficiaries) from days 1–12 only,
   fits MarkovModel per service, saves models/markov.joblib and models/token_context.joblib.
2. On day_13 compute the score distribution and write results/markov_eval.md with: percentiles
   (50, 90, 99, 99.5, 99.9), hold rate at thresholds 0.95/0.99/0.995, top 10 most anomalous
   normal chains with their top_factors (to sanity-check false positives).
3. Make the collusion pattern detectable: generate 50 collusion chains (new pair, 02:30 Amman,
   new beneficiaries) with the same generator utilities and report their detection rate at each
   threshold.
4. Performance: vectorize transition lookups (dict of arrays), keep score() < 2 ms.

Verify: python guard/anomaly/train_markov.py --data data/sim && pytest tests/unit/test_markov.py
```

## 4. Verification (Run It Yourself)

```bash
python guard/anomaly/train_markov.py --data data/sim && pytest tests/unit/test_markov.py
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- **P3-A** · Finalize Markov Handoff (AI-2)

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
