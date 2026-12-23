# P0-E · Database Schema

| | |
| --- | --- |
| **Responsible Member** | SEC-3 |
| **Phase** | 0: Shared Foundation (November 21, 08:30 to 12:00) |
| **Gate** | G0 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `sec3/schema` |
| **Depends On** | P0-A |

---

## 1. Before You Start

- [ ] **P0-A** · Repo Skeleton (M0) (SEC-4 (Thaer)) is merged into `main`. File: `phase0/P0-A_SEC-4_repo-skeleton.md`
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b sec3/schema
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P0-E: Database Schema`. Include the agent summary and any requests for other members in the description.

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

Task (SEC-3, files you own: infra/sql/init.sql, infra/sql/roles.sql, tests/integration/test_schema.py):

Write PostgreSQL 16 schema (loaded by the postgres container via /docker-entrypoint-initdb.d):
- accounts(id text pk, kind text check in ('individual','company'), daily_limit_jod numeric(18,3),
  balance_jod numeric(18,3) not null)
- beneficiaries(id text pk, iban text not null check (iban ~ '^JO[0-9]{2}[A-Z]{4}[0-9]{22}$'),
  first_seen timestamptz not null, is_attacker boolean not null default false)
- employees(id text pk, role text check in ('maker','checker','reviewer','operator'))
- events(event_id uuid pk, payment_id uuid not null, type text not null, service_id text not null,
  actor_id text, op_type text, channel text, amount_jod numeric(18,3), beneficiary_id text,
  account_id text, ts timestamptz not null, payload jsonb, sig text not null);
  index on (payment_id, ts).
- ledger(id bigserial pk, payment_id uuid unique not null, debit_account text, credit_beneficiary text,
  amount_jod numeric(18,3) check (amount_jod > 0), channel text, signed_at timestamptz,
  mode text check in ('legacy','guarded'))
- audit_log(id bigserial pk, ts timestamptz not null, payment_id uuid, decision text check in
  ('ALLOW','HOLD','BLOCK','FREEZE','BREAKER_RESET','REVIEW'), reason_codes jsonb not null,
  request jsonb not null, prev_hash char(64) not null, hash char(64) not null unique)
- review_queue(id bigserial pk, payment_id uuid not null, reason_codes jsonb, status text check in
  ('pending','approved','rejected') default 'pending', created_at timestamptz default now(),
  reviewers jsonb default '[]')
- A trigger on audit_log that raises on UPDATE or DELETE.

roles.sql: roles bank_app (rw on accounts, beneficiaries, events, ledger), guard_app
(INSERT, SELECT on audit_log; rw review_queue; SELECT events), dashboard_ro (SELECT all).
Superuser keeps full rights (needed for the tampering scenario 12).

Integration test (marked integration): connects to the compose postgres, asserts tables exist,
UPDATE on audit_log as guard_app fails, IBAN check rejects bad values.

Verify: make down && make up && pytest -m integration tests/integration/test_schema.py
```

## 4. Verification (Run It Yourself)

```bash
make down && make up && pytest -m integration tests/integration/test_schema.py
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- **P1-A** · Bank Services & Event Logger (M1) (SEC-4 (Thaer))
- **P1-C** · Signing Gateway (Legacy Mode) (SEC-1)
- **P1-D** · Hash-Chained Audit Log (SEC-3)

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
