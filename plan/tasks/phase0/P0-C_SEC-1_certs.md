# P0-C · Local Certificates

| | |
| --- | --- |
| **Responsible Member** | SEC-1 |
| **Phase** | 0: Shared Foundation (November 21, 08:30 to 12:00) |
| **Gate** | G0 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `sec1/certs` |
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
git checkout -b sec1/certs
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P0-C: Local Certificates`. Include the agent summary and any requests for other members in the description.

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

Task (SEC-1, files you own: infra/certs/gen_certs.sh, infra/certs/README.md,
tests/unit/test_certs.py):

Write an idempotent bash script infra/certs/gen_certs.sh that, using only OpenSSL:
1. Creates a local CA (EC P-256, 825 days) at infra/secrets/certs/ca.{key,crt}
   if it does not exist.
2. For each service id: payments_svc approvals_svc limits_svc payroll_svc guard signer_gateway
   guard_nginx signer_nginx dashboard — creates a key and a cert signed by the CA with
   CN=<service_id> and SAN DNS:<service_id>, DNS:localhost; extendedKeyUsage serverAuth,clientAuth.
3. Additionally creates "rogue" material by COPYING payments_svc.key/.crt into
   infra/secrets/certs/stolen/ (this simulates stolen credentials for the attack scenario —
   add a loud comment explaining this is intentional for the demo).
4. Never overwrites existing certs unless --force is given.
5. Sets file permissions 600 on keys.

infra/certs/README.md: how to run, how to inspect a cert (openssl x509 -noout -subject), and how
each container must only mount its own files.

tests/unit/test_certs.py: run the script into a temp dir (env var CERTS_DIR overrides output),
then assert each cert verifies against the CA and its CN matches.

Verify: bash infra/certs/gen_certs.sh && pytest tests/unit/test_certs.py
```

## 4. Verification (Run It Yourself)

```bash
bash infra/certs/gen_certs.sh && pytest tests/unit/test_certs.py
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- **P1-C** · Signing Gateway (Legacy Mode) (SEC-1)
- **P2-C** · mTLS & Provenance (SEC-1)

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
