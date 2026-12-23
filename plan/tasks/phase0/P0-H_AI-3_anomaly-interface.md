# P0-H · Anomaly Interface & Dummy Implementation

| | |
| --- | --- |
| **Responsible Member** | AI-3 |
| **Phase** | 0: Shared Foundation (November 21, 08:30 to 12:00) |
| **Gate** | G0 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `ai3/interface` |
| **Depends On** | P0-B |

---

## 1. Before You Start

- [ ] **P0-B** · Shared Contracts File (SEC-4 (Thaer)) is merged into `main`. File: `phase0/P0-B_SEC-4_contracts.md`
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b ai3/interface
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P0-H: Anomaly Interface & Dummy Implementation`. Include the agent summary and any requests for other members in the description.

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

Task (AI-3, files you own: guard/anomaly/__init__.py, guard/anomaly/stub.py,
guard/anomaly/README.md, tests/unit/test_anomaly_interface.py):

1. guard/anomaly/__init__.py exposes exactly the interface in docs/CONTRACTS.md:
   AnomalyResult (re-exported from bank/common/contracts.py) and
   score(req: AuthorizeRequest, history: list[Event]) -> AnomalyResult.
   It selects the backend by env ANOMALY_BACKEND = "stub" (default) | "combined".
   If the combined backend fails to load its model files, log an error and fall back to the stub,
   but set a module-level flag MODEL_DEGRADED=True that the guard can expose on /health.
   Any exception inside score() must be caught by a wrapper that returns
   AnomalyResult(score=1.0, is_anomalous=True, top_factors=["Model evaluation failed"], model="error")
   so that the guard HOLDs rather than ALLOWs.
2. stub.py: always returns score 0.0, is_anomalous False, model "stub".
3. README.md: how the security team should call it, and the latency budget.

Tests: stub returns valid result; wrapper converts exceptions to the HOLD-style result;
backend selection by env; a timing test that score() with the stub takes < 1 ms.

Verify: pytest tests/unit/test_anomaly_interface.py
```

## 4. Verification (Run It Yourself)

```bash
pytest tests/unit/test_anomaly_interface.py
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- **P1-H** · Features & Isolation Forest v1 (AI-3)
- **P2-E** · Guard API & Decision Logic (SEC-4 (Thaer))

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
