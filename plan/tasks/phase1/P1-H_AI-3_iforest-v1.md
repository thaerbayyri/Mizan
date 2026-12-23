# P1-H · Features & Isolation Forest v1

| | |
| --- | --- |
| **Responsible Member** | AI-3 |
| **Phase** | 1: Mock Bank & Data (November 21, 12:00 to 22:00) |
| **Gate** | G1 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `ai3/iforest` |
| **Depends On** | P0-G, P0-H |

---

## 1. Before You Start

- [ ] **P0-G** · Manual Sample Event Fixtures (AI-2) is merged into `main`. File: `phase0/P0-G_AI-2_sample-fixtures.md`
- [ ] **P0-H** · Anomaly Interface & Dummy Implementation (AI-3) is merged into `main`. File: `phase0/P0-H_AI-3_anomaly-interface.md`
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b ai3/iforest
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P1-H: Features & Isolation Forest v1`. Include the agent summary and any requests for other members in the description.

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

Task (AI-3, files you own: guard/anomaly/features.py, guard/anomaly/iforest.py,
tests/unit/test_features.py, tests/unit/test_iforest.py):

1. features.py:
   - FEATURES = ordered list: count, sum_jod, mean_jod, distinct_beneficiaries, new_beneficiaries,
     new_op_types, distinct_channels, distinct_actors, hour_sin, hour_cos, is_business_day.
   - minute_features_from_events(events: Iterable[Event], ctx) -> pandas DataFrame indexed by
     (service_id, minute) — used offline on parquet.
   - live_features(service_id, now, redis) -> np.ndarray — same computation from a live Redis
     window (keep the last 60 s of events per service in a ZSET "feat:<service_id>"); provide
     record_event(event, redis) to feed it.
   - A parity test helper proving offline and live give identical vectors for the same events.
2. iforest.py: class IForestModel: fit(df), score(vector) -> (score in [0,1] where higher = more
   anomalous, top_factors naming the 2 features most above their training p99,
   e.g. "Distinct beneficiaries much higher than usual"), save/load with joblib.
   IsolationForest(n_estimators=200, contamination="auto", random_state=42).
   Train now on tests/fixtures/sample_events.json.

Tests: offline/live parity with fakeredis; smurfing samples score above normal minutes;
determinism; score() < 3 ms.

Verify: pytest tests/unit/test_features.py tests/unit/test_iforest.py
```

## 4. Verification (Run It Yourself)

```bash
pytest tests/unit/test_features.py tests/unit/test_iforest.py
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- No task depends directly on this one. Notify lead SEC-4 upon merge.

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
