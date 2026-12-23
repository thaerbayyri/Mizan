# P1-D · Hash-Chained Audit Log

| | |
| --- | --- |
| **Responsible Member** | SEC-3 |
| **Phase** | 1: Mock Bank & Data (November 21, 12:00 to 22:00) |
| **Gate** | G1 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `sec3/audit` |
| **Depends On** | P0-E |

---

## 1. Before You Start

- [ ] **P0-E** · Database Schema (SEC-3) is merged into `main`. File: `phase0/P0-E_SEC-3_db-schema.md`
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b sec3/audit
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P1-D: Hash-Chained Audit Log`. Include the agent summary and any requests for other members in the description.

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

Task (SEC-3, files you own: guard/audit_log.py, scripts/verify_audit.py,
tests/unit/test_audit_chain.py, tests/scenarios/test_12_audit_tamper.py):

1. guard/audit_log.py:
   - compute_hash(prev_hash, row_without_hash) = sha256(prev_hash + canonical_json(row)).hexdigest()
     using bank/common/canonical.py.
   - append(conn, decision, payment_id, reason_codes, request) -> row: inside a transaction take
     pg_advisory_xact_lock(<constant>), read the last hash (genesis = 64 zeros), insert.
   - head(conn) -> (id, hash).
2. scripts/verify_audit.py [--database-url]: streams rows ordered by id, recomputes the chain,
   prints "OK <n> rows, head=<hash>" or "BROKEN at id=<id>: expected <h1> got <h2>"
   and exits 1. Also detects deleted rows (gap in ids) and reordered rows.
3. Unit tests with an in-memory list implementation of the same hashing functions.
4. Scenario 12 (integration + scenario markers): append 50 rows, then as superuser
   (a) UPDATE one row's decision bypassing the trigger with `SET session_replication_role = replica`,
   (b) DELETE one row; verify_audit must report the exact id each time.

Verify: pytest tests/unit/test_audit_chain.py && pytest -m integration tests/scenarios/test_12_audit_tamper.py
```

## 4. Verification (Run It Yourself)

```bash
pytest tests/unit/test_audit_chain.py && pytest -m integration tests/scenarios/test_12_audit_tamper.py
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- **P2-E** · Guard API & Decision Logic (SEC-4 (Thaer))

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
