# P2-D · Signing Gateway (Guarded Mode)

| | |
| --- | --- |
| **Responsible Member** | SEC-1 |
| **Phase** | 2: Attack & Deterministic Guard (November 21 night to November 22 14:00) |
| **Gate** | G2 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `sec1/signer-guarded` |
| **Depends On** | P2-C, P0-D, and signing token from P2-E |

---

## 1. Before You Start

- [ ] **P2-C** · mTLS & Provenance (SEC-1) is merged into `main`. File: `phase2/P2-C_SEC-1_mtls-provenance.md`
- [ ] **P0-D** · Signing & Keys (SEC-2) is merged into `main`. File: `phase0/P0-D_SEC-2_signing-keys.md`
- [ ] **P2-E** · Guard API & Decision Logic (SEC-4 (Thaer)) is merged into `main`. File: `phase2/P2-E_SEC-4_guard-api-decision.md`
- [ ] Note: P2-C, P0-D, and signing token from P2-E
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b sec1/signer-guarded
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P2-D: Signing Gateway (Guarded Mode)`. Include the agent summary and any requests for other members in the description.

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

Task (SEC-1, files you own: bank/signer_gateway.py, tests/integration/test_signer_guarded.py,
tests/scenarios/test_11_fail_closed.py):

Add SIGNER_MODE=guarded to signer_gateway per docs/SPEC.md §5.2:
- authorize_caller(request): require header X-Client-CN == "guard" (set by signer_nginx) AND a
  header X-Guard-Token containing a token verifiable with the guard public key from
  infra/keys/registry.json (bank/common/signing.verify_token). Token fields must match the request
  body (payment_id, amount_jod, channel) and decision == "ALLOW"; exp <= 30 s; nonce stored in
  Redis SET NX with 60 s TTL to block replay.
- Any failure -> 403 with a reason code, and log it.
- signer only reachable through signer_nginx.

Tests: valid token signs; wrong CN, missing token, expired token, replayed nonce, amount mismatch
-> 403. Scenario 11: stop the guard container, run payments submit and the attack replay ->
zero new ledger rows.

Verify: pytest -m integration tests/integration/test_signer_guarded.py tests/scenarios/test_11_fail_closed.py
```

## 4. Verification (Run It Yourself)

```bash
pytest -m integration tests/integration/test_signer_guarded.py tests/scenarios/test_11_fail_closed.py
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- No task depends directly on this one. Notify lead SEC-4 upon merge.

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
