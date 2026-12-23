# P1-E · Circuit Breaker (Static Thresholds)

| | |
| --- | --- |
| **Responsible Member** | SEC-3 |
| **Phase** | 1: Mock Bank & Data (November 21, 12:00 to 22:00) |
| **Gate** | G1 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `sec3/breaker` |
| **Depends On** | G0 |

---

## 1. Before You Start

- [ ] **Gate G0** verified and recorded in `docs/GATES.md`. Requirements are in `docs/BUILD_SEQUENCE.md`.
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b sec3/breaker
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P1-E: Circuit Breaker (Static Thresholds)`. Include the agent summary and any requests for other members in the description.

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

Task (SEC-3, files you own: guard/circuit_breaker.py, tests/unit/test_circuit_breaker.py):

Implement the circuit breaker from docs/SPEC.md §5.5 with STATIC limits only (dynamic baselines
arrive in phase 3 — design a `Thresholds` provider interface so baselines can be plugged in later).
- Sliding windows 60 s and 600 s per account, per channel, global; sum and count; Redis ZSET with
  score = epoch ms, member = "<payment_id>:<amount>"; trim old members on each call; use a
  Lua script or MULTI pipeline so check+record is atomic.
- Injectable clock (callable returning epoch ms) for tests.
- check_and_record(req) -> Trip(level, reason_codes, metrics) where level ∈ NORMAL, HOLD_NEW,
  CHANNEL_FROZEN, GLOBAL_FROZEN. Escalation: first breach of a channel limit -> HOLD_NEW for that
  channel; a second breach within 10 minutes -> CHANNEL_FROZEN; >= channels_simultaneous_alert
  channels breaching in the same 60 s -> GLOBAL_FROZEN with MULTI_CHANNEL_OUTFLOW.
- Frozen state persists in Redis (key breaker:state) until reset.
- reset(operator_id): two distinct operator ids within 10 minutes are required; the first call
  returns "pending", the second resets. Same operator twice -> rejected.
- Pure function `evaluate_windows(metrics, thresholds) -> level, reasons` separated from Redis IO.

Tests with fakeredis and fake clock: window expiry, per-account limit, escalation ladder,
3-channel global freeze, reset requires two people, frozen channel blocks only that channel.

Verify: pytest tests/unit/test_circuit_breaker.py
```

## 4. Verification (Run It Yourself)

```bash
pytest tests/unit/test_circuit_breaker.py
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- **P2-E** · Guard API & Decision Logic (SEC-4 (Thaer))

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
