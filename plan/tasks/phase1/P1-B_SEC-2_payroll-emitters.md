# P1-B · Payroll Service & Event Review

| | |
| --- | --- |
| **Responsible Member** | SEC-2 |
| **Phase** | 1: Mock Bank & Data (November 21, 12:00 to 22:00) |
| **Gate** | G1 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `sec2/payroll` |
| **Depends On** | P1-A (can start once `service_base.py` is merged) |

---

## 1. Before You Start

- [ ] **P1-A** · Bank Services & Event Logger (M1) (SEC-4 (Thaer)) is merged into `main`. File: `phase1/P1-A_SEC-4_bank-services.md`
- [ ] Note: P1-A (can start once `service_base.py` is merged)
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b sec2/payroll
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P1-B: Payroll Service & Event Review`. Include the agent summary and any requests for other members in the description.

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

Task (SEC-2, files you own: bank/payroll_svc.py, tests/unit/test_emitters.py,
tests/integration/test_payroll.py):

1. payroll_svc: POST /salary-batches {account_id, total_jod, employees_count, actor_id}
   -> emits CREATED and VALIDATED with op_type salary_batch and channel payroll; then the same
   approve / check-limits / submit flow as payments (reuse bank/common).
2. tests/unit/test_emitters.py: a static check that walks every service module and asserts that
   each service only ever emits event types allowed for it by guard/policies.yaml
   (workflows.*.emitters). Implement it by unit-testing each service's emit helper with a fake bus.
3. Review the events emitted by payments/approvals/limits from P1-A against docs/CONTRACTS.md.
   If you find a mismatch, do not edit their files — list them in your summary for SEC-4.

Verify: pytest tests/unit/test_emitters.py && pytest -m integration tests/integration/test_payroll.py
```

## 4. Verification (Run It Yourself)

```bash
pytest tests/unit/test_emitters.py && pytest -m integration tests/integration/test_payroll.py
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- No task depends directly on this one. Notify lead SEC-4 upon merge.

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
