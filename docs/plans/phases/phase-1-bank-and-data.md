# Phase 1 · Mock Bank & Data (`Phase 1` · Gate `G1`)

> **Goal:** Run a full mock bank that moves a payment from `CREATED` to `SETTLED` in `legacy` mode, and build the hash-chained audit log, static circuit breaker, 14-day generator (`data/sim/*.parquet`), and initial versions of `Markov` and `IsolationForest`.
> **Reference:** [`docs/BUILD_SEQUENCE.md`](../../BUILD_SEQUENCE.md) · **Log:** [`docs/GATES.md`](../../GATES.md) · **Guide:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md)
> **Current status:** `PENDING` (starts after `G0` closes)

---

## 1. Prerequisites Before Launch

- [ ] **Gate `G0` = `PASS`** in [`docs/GATES.md`](../../GATES.md).
- [ ] `infra/secrets/certs/` and `infra/keys/registry.json` generated locally.
- [ ] Postgres initialized with `P0-E` schema (`init.sql`, `roles.sql`).

---

## 2. Agent Spawn Waves

```mermaid
flowchart LR
    G0["Gate G0 PASS"] --> W1
    subgraph W1["Wave 1 — Parallel (highest priority: P1-F and P1-A)"]
        A["P1-A · SEC-4 (bank core + recorder)"]
        C["P1-C · SEC-1 (signer legacy)"]
        D["P1-D · SEC-3 (audit log)"]
        E["P1-E · SEC-3 (breaker static)"]
        F["P1-F · AI-1 (14-day generator) CRITICAL"]
        G["P1-G · AI-2 (tokens + markov v1)"]
        H["P1-H · AI-3 (features + iforest v1)"]
    end
    A --> B["Wave 2: P1-B · SEC-2 (payroll + emitters)"]
    W1 --> Gate["Gate G1 (docs/GATES.md)"]
    B --> Gate
```

> **`docker-compose.yml` concurrency warning:** Both `P1-A` (`SEC-4`) and `P1-C` (`SEC-1`) edit only their own service entry in `docker-compose.yml`. Do not run them on the same file at the same time — either merge `P1-A` then `P1-C`, or have `P1-C` submit an edit request for `signer_gateway` to be applied by `thaer` at merge.

### Task Table

| Wave | Task | Title | Role | Branch | Depends On | Prompt File |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `P1-F` ⚠️ | Simulated days generator (14 days) — **Critical Path** | [`AI-1`](../roles/role-ai1-data-dashboard.md) | `ai1/generator` | `P0-F` | [`P1-F`](../../../plan/tasks/phase1/P1-F_AI-1_offline-generator.md) |
| 1 | `P1-A` | Bank services & event recorder (`payments`, `approvals`, `limits`, `recorder`) | [`SEC-4`](../roles/role-sec4-lead-integration.md) | `sec4/bank` | `G0` (`P0-D`, `P0-E`) | [`P1-A`](../../../plan/tasks/phase1/P1-A_SEC-4_bank-services.md) |
| 1 | `P1-C` | Signing gateway in `legacy` mode | [`SEC-1`](../roles/role-sec1-provenance.md) | `sec1/signer-legacy` | `P0-C`, `P0-D`, `P0-E` | [`P1-C`](../../../plan/tasks/phase1/P1-C_SEC-1_signer-legacy.md) |
| 1 | `P1-D` | Hash-chained audit log & `verify_audit.py` | [`SEC-3`](../roles/role-sec3-containment.md) | `sec3/audit` | `P0-E` | [`P1-D`](../../../plan/tasks/phase1/P1-D_SEC-3_audit-log.md) |
| 1 | `P1-E` | Circuit breaker with static limits | [`SEC-3`](../roles/role-sec3-containment.md) | `sec3/breaker` | `G0` | [`P1-E`](../../../plan/tasks/phase1/P1-E_SEC-3_breaker-static.md) |
| 1 | `P1-G` | Event tokens & Markov v1 | [`AI-2`](../roles/role-ai2-markov.md) | `ai2/markov` | `P0-G` | [`P1-G`](../../../plan/tasks/phase1/P1-G_AI-2_markov-v1.md) |
| 1 | `P1-H` | Features & IsolationForest v1 | [`AI-3`](../roles/role-ai3-iforest-eval.md) | `ai3/iforest` | `P0-G`, `P0-H` | [`P1-H`](../../../plan/tasks/phase1/P1-H_AI-3_iforest-v1.md) |
| 2 | `P1-B` | Payroll service & emitters review | [`SEC-2`](../roles/role-sec2-state-machine.md) | `sec2/payroll` | `P1-A` (`service_base.py`) | [`P1-B`](../../../plan/tasks/phase1/P1-B_SEC-2_payroll-emitters.md) |

*(`P1-D` and `P1-E` can run in parallel because their files are completely separate: `audit_log.py` vs. `circuit_breaker.py`.)*

---

## 3. Critical Handoffs Within Phase 1

- **`P1-F` → `P2-G` & `P2-H`:** `data/sim/day_01.parquet` through `day_14.parquet` and `data/sim/meta.json` matching [`docs/CONTRACTS.md`](../../CONTRACTS.md) §2 (days 1–12 training, day 13 threshold calibration, day 14 held-out test).
- **`P1-A` (`bank/common/service_base.py`) → `P1-B`:** FastAPI factory for loading the private key, `/health`, and structured JSON logs.
- **`P1-D` & `P1-E` → `P2-E`:** `audit_log.append` and `circuit_breaker.check_and_record` ready before building the guard API.

---

## 4. Risks & Notes

- **`P1-F` is the longest task in this phase:** Launch it early in Wave 1; it must finish generating 14 days in under 5 minutes and be deterministic with `--seed 42`.
- **`approvals_svc` does not enforce Maker/Checker itself** (intentionally — the guard catches the violation in Scenario 3).
- **`signer_gateway` (`legacy`)** accepts any cryptographically valid request to establish the attack baseline in Phase 2.
- **`docker-compose.yml` layout:** When merging `P1-A`, `P1-C`, `P1-B`, verify every service still listens on internal port `8000` and `/health` returns 200.

---

## 5. Verification Commands & Gate `G1` Closure

```powershell
# PowerShell
python simulator/offline_generator.py --days 14 --seed 42
python -m ruff check . && python -m ruff format --check .
python -P -m pytest -m "not integration"
docker compose up -d --build
docker compose ps
python -P -m pytest -m integration tests/integration/test_e2e_payment.py tests/integration/test_signer_legacy.py tests/integration/test_payroll.py
```

**`G1` exit criteria:**
- [ ] A full payment flows `CREATED → VALIDATED → APPROVED → LIMIT_CHECKED → SIGNED → SETTLED` in `legacy` mode and is stored in Postgres.
- [ ] `data/sim/day_01..14.parquet` and `meta.json` exist with no ordering or maker/checker violations.
- [ ] Scenario `12` (`test_12_audit_tamper.py`) and `verify_audit.py` work and detect any tampering.
- [ ] `markov.py` v1 and `features.py` + `iforest.py` v1 pass unit tests.
- [ ] Update [`docs/GATES.md`](../../GATES.md).
