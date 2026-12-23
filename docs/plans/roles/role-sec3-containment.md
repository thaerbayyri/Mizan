# Agent Role Card: `SEC-3` (Containment & Audit: DB, Audit Log, Circuit Breaker, Sensitive Ops, Locust)

> **Human orchestrator:** `thaer` · **Scope:** Contain loss during any breach, guarantee a tamper-evident audit log (Scenarios 7, 8, 12), and benchmark performance with Locust.
> **Master guide:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md) · **Original source:** [`plan/obaida-tasks/TASKS.md`](../../../plan/obaida-tasks/TASKS.md)

---

## 1. Files Owned by This Role (Unified & Updated List)

**Existing files `[STUB]`:**
- `infra/sql/init.sql`
- `guard/audit_log.py`, `guard/circuit_breaker.py`, `guard/sensitive_ops.py`
- `scripts/verify_audit.py`
- `tests/load/locustfile.py`

**New files required by `P*.md` tasks `[CREATE]`:**
- `infra/sql/roles.sql` (`P0-E`)
- `guard/review.py`, `guard/api_review.py` (`P2-F` — missing from old `ROLE_PROMPT.md`!)
- `scripts/bench.py` (`P4-C`)
- `tests/integration/test_schema.py`
- `tests/unit/test_audit_chain.py`, `tests/unit/test_circuit_breaker.py`, `tests/unit/test_sensitive_ops.py`
- `tests/scenarios/test_07_velocity_burst.py`, `tests/scenarios/test_08_sensitive.py`, `tests/scenarios/test_12_audit_tamper.py`

**Shared-file entries `[ENTRY]`:**
- `Makefile`: `verify-audit` and `bench` targets (coordinate with `thaer` / `SEC-4`).

**Forbidden `[FORBIDDEN]`:** `guard/{api,decision,reasons,token,state_machine,policies,idempotency,provenance,attestor}.py` (to mount `api_review.py`, ask `thaer`/`SEC-4` to add one `include_router` line in `guard/api.py`), `guard/anomaly/*`, `bank/*`, `infra/{certs,keys,nginx}/*`, `simulator/*`, `dashboard/*`, `docker-compose.yml`.

---

## 2. Task Sequence (In Order)

| Phase | Task | Title | Branch | Depends On | Prompt File |
| --- | --- | --- | --- | --- | --- |
| 0 | `P0-E` | Database schema (`init.sql`, `roles.sql`) | `sec3/schema` | `P0-A` | [`P0-E`](../../../plan/tasks/phase0/P0-E_SEC-3_db-schema.md) |
| 1 | `P1-D` | Hash-chained audit log & `verify_audit.py` (S12) | `sec3/audit` | `P0-E` | [`P1-D`](../../../plan/tasks/phase1/P1-D_SEC-3_audit-log.md) |
| 1 | `P1-E` | Circuit breaker with static limits | `sec3/breaker` | `G0` | [`P1-E`](../../../plan/tasks/phase1/P1-E_SEC-3_breaker-static.md) |
| 2 | `P2-F` | Sensitive ops, review queue, & breaker wiring (S08) | `sec3/sensitive-review` | `P2-E` | [`P2-F`](../../../plan/tasks/phase2/P2-F_SEC-3_sensitive-review.md) |
| 3 | `P3-D` | Dynamic circuit breaker limits (S07) | `sec3/dynamic-breaker` | `P2-H` (`baselines.json`) | [`P3-D`](../../../plan/tasks/phase3/P3-D_SEC-3_breaker-dynamic.md) |
| 4 | `P4-C` | Locust performance benchmark (`bench.py`) | `sec3/bench` | `G3` | [`P4-C`](../../../plan/tasks/phase4/P4-C_SEC-3_bench.md) |

*(`P1-D` and `P1-E` can run in parallel in Phase 1 because their files are completely separate.)*

---

## 3. Handoffs & Interfaces with Other Roles

- **Receives from:** `AI-3` (`guard/anomaly/models/baselines.json` for `P3-D`), `SEC-4` (`guard/api.py`, `guard/decision.py`, `guard/policies.yaml`).
- **Delivers to:**
  - `SEC-4` & `SEC-1`: `init.sql`, `roles.sql` (after `G0`).
  - `SEC-4`: `audit_log.append`, `circuit_breaker`, and `api_review.py` (one router mounted in `guard/api.py`).
  - `AI-1`: review queue and breaker reset endpoints (for `P4-D`).
- **Reason codes used (all present in `CONTRACTS.md`):**
  `VELOCITY_EXCEEDED`, `MULTI_CHANNEL_OUTFLOW`, `SENSITIVE_OP`, `NEW_OP_TYPE`, `NEW_BENEFICIARY_LARGE`, `OFF_HOURS_LARGE`.

---

## 4. Role-Specific Notes for `SEC-3`

1. **`init.sql` does not re-run automatically** on an existing Postgres volume; inform `thaer` if `docker compose down -v` is needed (never run it yourself).
2. **Least privilege:** The guard DB role has `INSERT` and `SELECT` only on `audit_log` + a trigger blocking `UPDATE`/`DELETE` + `pg_advisory_xact_lock` to prevent write races.
3. **`verify_audit.py`:** Recomputes `sha256(prev_hash + canonical_json(row_without_hash))`, prints the first broken row number, and exits with code `1` on tampering (even by superuser).
4. **Circuit breaker:** 60s and 600s windows on Redis ZSET; ladder `NORMAL → HOLD_NEW → CHANNEL_FROZEN → GLOBAL_FROZEN`; limit = `min(static_cap, mean + k*std)` from `guard/anomaly/models/baselines.json`; reset requires **two distinct operators within 10 minutes**.

---

## 5. Quick Agent Launch Template

```text
Role: SEC-3 (Containment & Audit: DB Schema, Audit Log, Circuit Breaker, Sensitive Ops, Locust)
Instructor: docs/plans/AI_AGENT_INSTRUCTOR.md
Role spec: docs/plans/roles/role-sec3-containment.md
Task: [TASK_ID] — read plan/tasks/phase[N]/[TASK_FILE].md and docs/plans/phases/phase-[N]-*.md
Branch: [BRANCH]
Follow Plan -> wait for "go" -> Implement -> Ruff & Verify -> Final Report.
```
