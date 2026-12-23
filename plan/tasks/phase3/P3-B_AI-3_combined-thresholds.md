# P3-B · Combine Models, Tune Threshold & Connect to Guard

| | |
| --- | --- |
| **Responsible Member** | AI-3 |
| **Phase** | 3: AI Integration (November 22, 14:00 to 23:00) |
| **Gate** | G3 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `ai3/combined` |
| **Depends On** | P3-A, P2-H |

---

## 1. Before You Start

- [ ] **P3-A** · Finalize Markov Handoff (AI-2) is merged into `main`. File: `phase3/P3-A_AI-2_markov-final.md`
- [ ] **P2-H** · Train Isolation Forest & Baselines File (AI-3) is merged into `main`. File: `phase2/P2-H_AI-3_iforest-baselines.md`
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b ai3/combined
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P3-B: Combine Models, Tune Threshold & Connect to Guard`. Include the agent summary and any requests for other members in the description.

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

Task (AI-3, files you own: guard/anomaly/combined.py, guard/anomaly/train.py,
guard/anomaly/__init__.py, Makefile target "train" (ask SEC-4 to approve the Makefile change),
models/thresholds.json):

1. combined.py: load markov + token context + iforest + thresholds; score(req, history) ->
   AnomalyResult with score = max(markov_pct, iforest_pct), is_anomalous if either exceeds its own
   threshold, top_factors merged (max 3, deduplicated), model="combined". Feeds the live feature
   window via features.record_event for each authorize call.
2. train.py: one entry point running offline_generator (if data missing) -> train_markov ->
   train_iforest -> baselines -> threshold calibration on day_13 so that the share of PAYMENTS
   held because of the model is ≤ 0.4%. Write models/thresholds.json
   {"markov": t1, "iforest": t2, "calibrated_on": "day_13", "target_hold_rate": 0.004,
   "achieved_hold_rate": x}.
3. Make ANOMALY_BACKEND=combined the default in docker-compose for the guard, with the models
   directory mounted read-only. Keep the stub fallback behavior.
4. Run the full guard with normal_day.py for 5 minutes and confirm /authorize p95 latency is
   still < 50 ms; if not, profile and optimize (cache feature windows, avoid pandas in the hot path).

Verify: make train && ANOMALY_BACKEND=combined make up && python simulator/normal_day.py --rate 10 --duration 300
        check GET /health shows model loaded and not degraded
```

## 4. Verification (Run It Yourself)

```bash
make train && ANOMALY_BACKEND=combined make up && python simulator/normal_day.py --rate 10 --duration 300
        check GET /health shows model loaded and not degraded
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- **P3-C** · Evaluation & Scenario Tests 6, 9 & 10 (AI-3)
- **P3-F** · Integration Review (SEC-4 (Thaer))

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
