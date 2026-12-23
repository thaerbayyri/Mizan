# P0-D · Signing & Keys

| | |
| --- | --- |
| **Responsible Member** | SEC-2 |
| **Phase** | 0: Shared Foundation (November 21, 08:30 to 12:00) |
| **Gate** | G0 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `sec2/signing` |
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
git checkout -b sec2/signing
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P0-D: Signing & Keys`. Include the agent summary and any requests for other members in the description.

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

Task (SEC-2, files you own: bank/common/signing.py, bank/common/canonical.py,
infra/keys/gen_keys.py, tests/unit/test_signing.py):

1. bank/common/canonical.py: canonical_json(obj) -> bytes exactly as in docs/CONTRACTS.md.
   Decimals must be serialized as strings with 3 decimal places; reject floats for amount_jod.
2. infra/keys/gen_keys.py: generates an Ed25519 key pair per service id
   (payments_svc approvals_svc limits_svc payroll_svc guard signer_gateway) into
   infra/secrets/keys/<svc>.pem (PKCS8, mode 600) and writes public keys to
   infra/keys/registry.json as {"<svc>": "<base64 raw public key>"}. Idempotent; --force to rotate.
   Also copy payments_svc.pem to infra/secrets/keys/stolen/ (attack simulation, comment why).
3. bank/common/signing.py:
   - load_private_key(path), load_registry(path)
   - sign_event(event: Event, key) -> Event   (fills "sig" over canonical_json of event minus sig)
   - verify_event(event: Event, registry) -> bool   (False on unknown service, bad base64, bad sig;
     never raises)
   - sign_token(payload: dict, key) / verify_token(token, public_key, now) for the guard->signer
     authorization token (fields: payment_id, amount_jod, channel, decision, nonce, exp).
     Reject if exp < now.
   Use Event from bank/common/contracts.py.

Tests: round trip; changing any single field (amount, actor_id, type, ts) breaks verification;
signature by another service's key fails; unknown service fails; expired token fails;
canonical JSON is stable across dict ordering and handles Arabic text.

Verify: python infra/keys/gen_keys.py && pytest tests/unit/test_signing.py
```

## 4. Verification (Run It Yourself)

```bash
python infra/keys/gen_keys.py && pytest tests/unit/test_signing.py
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- **P1-A** · Bank Services & Event Logger (M1) (SEC-4 (Thaer))
- **P1-C** · Signing Gateway (Legacy Mode) (SEC-1)
- **P2-B** · Policies, State Machine & Deduplication (SEC-2)
- **P2-D** · Signing Gateway (Guarded Mode) (SEC-1)

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
