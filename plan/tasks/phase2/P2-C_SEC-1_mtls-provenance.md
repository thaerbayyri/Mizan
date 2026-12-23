# P2-C · mTLS & Provenance

| | |
| --- | --- |
| **Responsible Member** | SEC-1 |
| **Phase** | 2: Attack & Deterministic Guard (November 21 night to November 22 14:00) |
| **Gate** | G2 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `sec1/provenance` |
| **Depends On** | P0-C. Start immediately: all logic is testable with a fake attestor. Full Scenario 1 testing requires the guard API built in parallel by SEC-4. |

---

## 1. Before You Start

- [ ] **P0-C** · Local Certificates (SEC-1) is merged into `main`. File: `phase0/P0-C_SEC-1_certs.md`
- [ ] Note: P0-C. Start immediately: all logic is testable with a fake attestor. Full Scenario 1 testing requires the guard API built in parallel by SEC-4.
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b sec1/provenance
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P2-C: mTLS & Provenance`. Include the agent summary and any requests for other members in the description.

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

Task (SEC-1, files you own: infra/nginx/guard.conf, infra/nginx/signer.conf, guard/attestor.py,
guard/provenance.py, scripts/pin_images.py, docker-compose.yml entries for guard_nginx,
signer_nginx, docker-proxy, tests/unit/test_provenance.py, tests/scenarios/test_01_rogue_container.py):

1. nginx (guard.conf): listen 443 ssl; ssl_verify_client on; ssl_client_certificate ca.crt;
   proxy to guard:8000 on network guard_internal; set X-Client-CN from $ssl_client_s_dn parsed
   to the CN (use a map), X-Real-IP $remote_addr; strip any incoming X-Client-CN header.
   The guard container is attached ONLY to guard_internal. Same for signer.conf in front of
   signer_gateway.
2. docker-proxy: tecnativa/docker-socket-proxy with CONTAINERS=1 and everything else 0,
   /var/run/docker.sock mounted read-only, only reachable from guard_internal.
3. guard/attestor.py: image_for_ip(ip) -> image_id | None via GET /containers/json on the proxy,
   matching NetworkSettings.Networks.*.IPAddress; 10 s cache; on any error return None
   (fail-closed). Note: nginx sees the client's bank_net IP, so the attestor must look up the
   bank_net address — document this.
4. guard/provenance.py: trusted(cn, ip, op_type, policy, lock, attestor) -> Result(ok, reasons):
   UNTRUSTED_SOURCE if cn unknown, image unknown or not pinned for that cn, or attestor returns
   None; OP_NOT_ALLOWED if op_type not in allowed_ops. Pure logic, attestor injected.
5. scripts/pin_images.py: after `docker compose build`, writes guard/trusted_images.lock.json
   {service_id: [image_id]} for bank services only; never includes the rogue image; prints a diff
   versus the previous lock.
6. Add PROVENANCE_IMAGE_CHECK=off support for unit tests only (refuse if ENV=production).

Tests: unit tests with a fake attestor for every branch; scenario 01 (integration): rogue container
with the stolen payments_svc cert calls the guard -> first request BLOCK with UNTRUSTED_SOURCE;
request without client cert rejected by nginx (HTTP 400); stopping docker-proxy -> BLOCK.

Verify: make setup && python scripts/pin_images.py && pytest tests/unit/test_provenance.py
        pytest -m "integration and scenario" -k 01
```

## 4. Verification (Run It Yourself)

```bash
make setup && python scripts/pin_images.py && pytest tests/unit/test_provenance.py
        pytest -m "integration and scenario" -k 01
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- **P2-D** · Signing Gateway (Guarded Mode) (SEC-1)
- **P2-E** · Guard API & Decision Logic (SEC-4 (Thaer))

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
