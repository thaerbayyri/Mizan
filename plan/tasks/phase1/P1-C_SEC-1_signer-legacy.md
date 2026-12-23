# P1-C · Signing Gateway (Legacy Mode)

| | |
| --- | --- |
| **Responsible Member** | SEC-1 |
| **Phase** | 1: Mock Bank & Data (November 21, 12:00 to 22:00) |
| **Gate** | G1 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `sec1/signer-legacy` |
| **Depends On** | P0-C, P0-D, P0-E |

---

## 1. Before You Start

- [ ] **P0-C** · Local Certificates (SEC-1) is merged into `main`. File: `phase0/P0-C_SEC-1_certs.md`
- [ ] **P0-D** · Signing & Keys (SEC-2) is merged into `main`. File: `phase0/P0-D_SEC-2_signing-keys.md`
- [ ] **P0-E** · Database Schema (SEC-3) is merged into `main`. File: `phase0/P0-E_SEC-3_db-schema.md`
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b sec1/signer-legacy
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P1-C: Signing Gateway (Legacy Mode)`. Include the agent summary and any requests for other members in the description.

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

Task (SEC-1, files you own: bank/signer_gateway.py, tests/integration/test_signer_legacy.py,
docker-compose.yml entry for signer_gateway only):

Implement signer_gateway per docs/SPEC.md §5.2 in SIGNER_MODE=legacy only (guarded mode comes in
phase 2, but structure the code so a mode check is a single function `authorize_caller(request)`).
- POST /sign {payment_id, account_id, beneficiary_id, amount_jod, channel, op_type}
- legacy: accept any caller (this models today's bank).
- On sign: emit SIGNED (signed with signer_gateway key), in ONE DB transaction debit the account
  balance and insert into ledger (payment_id unique -> second sign of same payment fails with 409),
  then emit SETTLED.
- GET /stats -> totals settled, and total settled to beneficiaries with is_attacker=true
  ("loss_jod"). This is what the dashboard and baseline script read.
- Listen plain HTTP for now on bank_net; mTLS via nginx is added in phase 2.

Integration test: sign a payment -> ledger row, balance decreased, SIGNED and SETTLED events
exist; signing the same payment twice -> 409; /stats loss counts only attacker beneficiaries.

Verify: pytest -m integration tests/integration/test_signer_legacy.py
```

## 4. Verification (Run It Yourself)

```bash
pytest -m integration tests/integration/test_signer_legacy.py
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- **P2-J** · Dashboard Skeleton (AI-1)

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
