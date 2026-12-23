# obaida tasks

**Role:** Computer Science (software engineering)  
**Tracks:** SEC-3  


Do tasks in the order below; do not start one before its dependencies are merged to `main`. Each task file holds the full ready-to-paste prompt, verify commands and who is waiting on it. Use `ROLE_PROMPT.md` first.


## SEC-3: containment and audit (DB schema, audit log, circuit breaker, sensitive ops, Locust)

Owned files: infra/sql/init.sql, guard/audit_log.py, guard/circuit_breaker.py, guard/sensitive_ops.py, scripts/verify_audit.py, tests/load/

| # | Task | Phase | Branch | Depends on | File |
| --- | --- | --- | --- | --- | --- |
| 1 | **P0-E** Database schema | 0 | `sec3/schema` | P0-A | [`phase0/P0-E_SEC-3_db-schema.md`](../tasks/phase0/P0-E_SEC-3_db-schema.md) |
| 2 | **P1-D** Hash-chained audit log | 1 | `sec3/audit` | P0-E | [`phase1/P1-D_SEC-3_audit-log.md`](../tasks/phase1/P1-D_SEC-3_audit-log.md) |
| 3 | **P1-E** Circuit breaker with static limits | 1 | `sec3/breaker` | G0 | [`phase1/P1-E_SEC-3_breaker-static.md`](../tasks/phase1/P1-E_SEC-3_breaker-static.md) |
| 4 | **P2-F** Sensitive ops, review queue, and circuit breaker wiring | 2 | `sec3/sensitive-review` | P2-E | [`phase2/P2-F_SEC-3_sensitive-review.md`](../tasks/phase2/P2-F_SEC-3_sensitive-review.md) |
| 5 | **P3-D** Dynamic circuit breaker limits and Scenario 7 | 3 | `sec3/dynamic-breaker` | P2-H (`baselines.json`) | [`phase3/P3-D_SEC-3_breaker-dynamic.md`](../tasks/phase3/P3-D_SEC-3_breaker-dynamic.md) |
| 6 | **P4-C** Performance benchmark with Locust | 4 | `sec3/bench` | G3 | [`phase4/P4-C_SEC-3_bench.md`](../tasks/phase4/P4-C_SEC-3_bench.md) |
