# P2-F · Sensitive Ops, Review Queue & Breaker Integration

| | |
| --- | --- |
| **Responsible Member** | SEC-3 |
| **Phase** | 2: Attack & Deterministic Guard (November 21 night to November 22 14:00) |
| **Gate** | G2 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `sec3/sensitive-review` |
| **Depends On** | P2-E |

---

## 1. Before You Start

- [ ] **P2-E** · Guard API & Decision Logic (SEC-4 (Thaer)) is merged into `main`. File: `phase2/P2-E_SEC-4_guard-api-decision.md`
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b sec3/sensitive-review
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P2-F: Sensitive Ops, Review Queue & Breaker Integration`. Include the agent summary and any requests for other members in the description.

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

Task (SEC-3, files you own: guard/sensitive_ops.py, guard/review.py, guard/api_review.py
(router mounted by api.py — ask SEC-4 to add one include_router line), tests/unit/test_sensitive_ops.py,
tests/integration/test_review.py, tests/scenarios/test_08_sensitive.py):

1. sensitive_ops.check(req, history, policy, now) -> list[reason codes]: SENSITIVE_OP,
   NEW_OP_TYPE (op_type never used by this service in history store), NEW_BENEFICIARY_LARGE,
   OFF_HOURS_LARGE (Asia/Amman business hours from policy). Pure function; history store
   interface injected (Redis set "ops_seen:<service_id>", beneficiary first_seen from Postgres).
2. review.py + api_review.py: GET /review (pending), POST /review/{id} {reviewer_id, action}.
   Reviewer must be role reviewer, not the maker and not any checker of that payment; sensitive
   items need two distinct reviewers; on approval call decision's "forward to signer" function;
   every action appended to the audit log with decision REVIEW.
3. POST /breaker/reset and GET /breaker in the same router using circuit_breaker.reset.

Tests: each sensitive rule; reviewer constraints; scenario 08 grant_permission and change_limit ->
HOLD, never ALLOW or BLOCK; approved by two reviewers -> settles.

Verify: pytest tests/unit/test_sensitive_ops.py && pytest -m integration tests/integration/test_review.py tests/scenarios/test_08_sensitive.py
```

## 4. Verification (Run It Yourself)

```bash
pytest tests/unit/test_sensitive_ops.py && pytest -m integration tests/integration/test_review.py tests/scenarios/test_08_sensitive.py
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- **P4-D** · Finalize Dashboard (AI-1)

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
