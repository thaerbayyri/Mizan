# Agent Role Card: `SEC-1` (Source & Identity: Certs, mTLS, Signer, Provenance)

> **Human orchestrator:** `thaer` · **Scope:** Stop the Binance-style attack (Scenario 1) and protect the signing gateway (Scenario 11).
> **Master guide:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md) · **Original source:** [`plan/omar-tasks/TASKS.md`](../../../plan/omar-tasks/TASKS.md)

---

## 1. Files Owned by This Role

**Existing files `[STUB]` or `[CONFIG]`:**
- `infra/nginx/guard.conf`, `infra/nginx/signer.conf` `[CONFIG — currently HTTP]`
- `bank/signer_gateway.py`, `guard/provenance.py`, `guard/attestor.py`, `scripts/pin_images.py` `[STUB]`
- `docs/DECISIONS.md` (provenance/mTLS sections in `P4-F`)

**New files required by `P*.md` tasks `[CREATE]`:**
- `infra/certs/gen_certs.sh`, `infra/certs/README.md`
- `tests/unit/test_certs.py`, `tests/unit/test_provenance.py`
- `tests/integration/test_signer_legacy.py`, `tests/integration/test_signer_guarded.py`
- `tests/scenarios/test_01_rogue_container.py`, `tests/scenarios/test_11_fail_closed.py`
- `docs/ARCHITECTURE.md` (in `P4-F`)

**Shared-file entries `[ENTRY]`:**
- `docker-compose.yml`: `signer_gateway`, `signer_nginx`, `guard_nginx`, and `docker-proxy` entries only (sequentially — no concurrency with other roles).

**Forbidden `[FORBIDDEN]`:** `guard/{api,decision,reasons,token,state_machine,policies,idempotency,circuit_breaker,sensitive_ops,review,api_review,audit_log}.py`, `guard/anomaly/*`, `bank/{payments,approvals,limits,payroll}_svc.py`, `bank/common/*`, `infra/keys/*`, `infra/sql/*`, `simulator/*`, `dashboard/*`.

---

## 2. Task Sequence (In Order)

| Phase | Task | Title | Branch | Depends On | Prompt File |
| --- | --- | --- | --- | --- | --- |
| 0 | `P0-C` | Local certs (`gen_certs.sh`) | `sec1/certs` | `P0-A` | [`P0-C`](../../../plan/tasks/phase0/P0-C_SEC-1_certs.md) |
| 1 | `P1-C` | Signing gateway in `legacy` mode | `sec1/signer-legacy` | `P0-C`, `P0-D`, `P0-E` | [`P1-C`](../../../plan/tasks/phase1/P1-C_SEC-1_signer-legacy.md) |
| 2 | `P2-C` | mTLS, provenance, & image pinning (S01) | `sec1/provenance` | `P0-C` | [`P2-C`](../../../plan/tasks/phase2/P2-C_SEC-1_mtls-provenance.md) |
| 2 | `P2-D` | Signing gateway in `guarded` mode + fail-closed (S11) | `sec1/signer-guarded` | `P2-C`, `P0-D`, `P2-E` | [`P2-D`](../../../plan/tasks/phase2/P2-D_SEC-1_signer-guarded.md) |
| 4 | `P4-F` | Architecture docs (`ARCHITECTURE.md` + mTLS/provenance decisions) | `sec1/docs` | `G3` | [`P4-F`](../../../plan/tasks/phase4/P4-F_SEC-1_docs.md) |

---

## 3. Handoffs & Interfaces with Other Roles

- **Receives from:** `SEC-2` (`bank/common/signing.py`, `verify_token` / `infra/keys/registry.json`), `SEC-3` (`init.sql`), `SEC-4` (`guard/token.py`, `guard/api.py`).
- **Delivers to:**
  - `SEC-4`: `guard/provenance.py`, `guard_nginx`, `signer_nginx`, `guard/trusted_images.lock.json` (for `P2-E`).
  - `AI-1`: `signer_gateway` (for `P2-J`).
- **Reason codes to request from `thaer` / `SEC-4` in `guard/reasons.py`:**
  - `UNTRUSTED_SOURCE` (present in `CONTRACTS.md`)
  - **`OP_NOT_ALLOWED`** (not in `CONTRACTS.md` — request `thaer`'s approval in `P2-C`!)

---

## 4. Role-Specific Notes for `SEC-1`

1. **Windows:** `infra/certs/gen_certs.sh` requires `bash` (Git Bash or WSL) and `openssl`. Support `CERTS_DIR` for temporary `pytest` runs, and set `chmod 600` on keys.
2. **Stolen cert copy (demo only):** `gen_certs.sh` copies `payments_svc`'s cert and key into `infra/secrets/certs/stolen/` with a clear comment noting it is intentional for the Binance attack scenario.
3. **Client IP in `attestor.py`:** nginx sees the client IP on `bank_net`; search `NetworkSettings.Networks.*.IPAddress` (and document `bank_net`). On any error from `docker-socket-proxy`, return `None` (fail-closed).
4. **nginx on Alpine:** Use `127.0.0.1` in healthchecks rather than `localhost`. Configure `proxy_set_header X-Client-CN` to wipe any client-supplied value and replace it with the CN extracted from the mTLS cert.
5. **Guarded signing gateway (`P2-D`):** `X-Client-CN == "guard"` + valid `X-Guard-Token` matching body (`payment_id`, `amount_jod`, `channel`) + `exp <= 30s` + nonce in Redis (`SET NX EX 60`).

---

## 5. Quick Agent Launch Template

```text
Role: SEC-1 (Source & Identity: Certs, mTLS, Signer, Attestor, Provenance, Architecture Docs)
Instructor: docs/plans/AI_AGENT_INSTRUCTOR.md
Role spec: docs/plans/roles/role-sec1-provenance.md
Task: [TASK_ID] — read plan/tasks/phase[N]/[TASK_FILE].md and docs/plans/phases/phase-[N]-*.md
Branch: [BRANCH]
Follow Plan -> wait for "go" -> Implement -> Ruff & Verify -> Final Report.
```
