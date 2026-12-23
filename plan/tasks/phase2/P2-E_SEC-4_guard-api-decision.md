# P2-E · Guard API & Decision Logic

| | |
| --- | --- |
| **Responsible Member** | SEC-4 (Thaer) |
| **Phase** | 2: Attack & Deterministic Guard (November 21 night to November 22 14:00) |
| **Gate** | G2 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `sec4/guard-api` |
| **Depends On** | P2-B, `provenance.py` from P2-C, P1-D, P1-E, and P0-H |

---

## 1. Before You Start

- [ ] **P2-B** · Policies, State Machine & Deduplication (SEC-2) is merged into `main`. File: `phase2/P2-B_SEC-2_state-machine.md`
- [ ] **P2-C** · mTLS & Provenance (SEC-1) is merged into `main`. File: `phase2/P2-C_SEC-1_mtls-provenance.md`
- [ ] **P1-D** · Hash-Chained Audit Log (SEC-3) is merged into `main`. File: `phase1/P1-D_SEC-3_audit-log.md`
- [ ] **P1-E** · Circuit Breaker (Static Thresholds) (SEC-3) is merged into `main`. File: `phase1/P1-E_SEC-3_breaker-static.md`
- [ ] **P0-H** · Anomaly Interface & Dummy Implementation (AI-3) is merged into `main`. File: `phase0/P0-H_AI-3_anomaly-interface.md`
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b sec4/guard-api
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P2-E: Guard API & Decision Logic`. Include the agent summary and any requests for other members in the description.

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

Task (SEC-4, files you own: guard/api.py, guard/decision.py, guard/reasons.py, guard/token.py,
guard/Dockerfile, docker-compose.yml entry for guard, tests/unit/test_decision.py,
tests/unit/test_reasons.py, tests/integration/test_guard_flow.py):

1. guard/decision.py: authorize(req, ctx, deps) exactly in the order of docs/SPEC.md §5.8:
   provenance -> state machine -> idempotency -> circuit breaker -> sensitive ops (call
   deps.sensitive_ops.check if available, else no-op) -> anomaly.score. Decisions ALLOW, HOLD,
   BLOCK, FREEZE. Wrap the whole thing so any exception -> BLOCK with GUARD_ERROR. Always call
   audit_log.append BEFORE returning. Measure latency_ms.
   On ALLOW: emit SIGN_REQUESTED (signed with the guard key), mint the signer token
   (guard/token.py), call signer via signer_nginx with the guard client cert, return its result.
   On HOLD: insert into review_queue.
2. guard/api.py: FastAPI app. POST /authorize (reads X-Client-CN and X-Real-IP set by nginx;
   rejects if absent), GET /health (redis, postgres, policy loaded, model state from
   guard.anomaly.MODEL_DEGRADED), GET /decisions?since= for the dashboard.
   Startup: load_policy (refuse to start on error), load registry and lock file.
3. guard/reasons.py: every reason code from docs/CONTRACTS.md with Arabic and English text, and
   a helper to(codes) -> (ar_list, en_list). Test that every code used anywhere in guard/ exists here.
4. Dockerfile: non-root user, no signing keys of the bank mounted, only the guard key/cert.

Tests: unit tests for decision ordering with fakes (e.g. untrusted source short-circuits before
state machine; exception -> BLOCK; audit written for every outcome). Integration: normal payment
through the guard in guarded mode settles; payment without approval -> BLOCK with reason.

Verify: pytest tests/unit/test_decision.py tests/unit/test_reasons.py
        SIGNER_MODE=guarded make up && pytest -m integration tests/integration/test_guard_flow.py
        make guarded  (replay must be blocked on the first request)
```

## 4. Verification (Run It Yourself)

```bash
pytest tests/unit/test_decision.py tests/unit/test_reasons.py
        SIGNER_MODE=guarded make up && pytest -m integration tests/integration/test_guard_flow.py
        make guarded  (replay must be blocked on the first request)
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- **P2-D** · Signing Gateway (Guarded Mode) (SEC-1)
- **P2-F** · Sensitive Ops, Review Queue & Breaker Integration (SEC-3)
- **P2-J** · Dashboard Skeleton (AI-1)

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
