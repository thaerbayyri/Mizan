# Phase 4 Report: Verification, Numbers & Dual Dashboards (`Gate G4`)

- **Project:** Flow Guard (Mizan)
- **Date:** 2026-12-23
- **Branch:** `fix/egm-review-phase4-dashboards` (includes `phase4/verification-and-numbers`, `phase5/demo` dual dashboards, EGM Goldfish review fixes, and final verification closure)
- **Gate Status:** **`PASS`** — All 12 scenarios (`13/13`), red-team tests (`7/7`), numbers consistency checks, dual-dashboard live tests, hash-chained audit verification, and **all 4 core quantitative targets** pass.

---

## 1. Executive Summary

Phase 4 (`P4-A` through `P4-G`), the English LTR dual-dashboard split, and every EGM Goldfish review finding (including all four previously deferred follow-ups) are complete and verified:

- **Legacy baseline (`P2-A` / `P4-A`):** Re-executed against seeded `is_attacker=true` beneficiaries in `SIGNER_MODE=legacy` (`docker-compose.legacy.yml`): `46/50` unauthorized requests accepted, **`3,031,756.186 JOD` loss** ([`results/baseline.json`](../results/baseline.json)).
- **Guarded attack (`P4-A`):** `50/50` unauthorized requests blocked (`BLOCK: 50`), **`3,530,494.679 JOD` protected**, **`0.000 JOD` loss**, detection time **`0.5720 s`** ([`results/guarded.json`](../results/guarded.json)).
- **All 12 scenarios (`P4-A`):** `13/13` passing (`results/scenarios.xml`) and compiled into [`results/metrics.md`](../results/metrics.md).
- **Combined AI evaluation (`P3-C` / `P4-E`):** Held-out `day_14` (`7,747` chains) normal HOLD rate **`0.25%`** (`< 0.5%` target), collusion detection **`100.0%`** (`50/50`), Scenario 6 smurfing score **`0.9998`** (`is_anomalous = True`), CPU latency `p50 / p95 = 0.18 ms / 0.29 ms` ([`results/ai_eval.json`](../results/ai_eval.json)).
- **Red team (`P4-B`):** `7/7` tests passing in [`tests/redteam/test_redteam.py`](../tests/redteam/test_redteam.py) with 4-network isolation (`bank_net`, `guard_internal`, `attest_internal`, `signer_internal`), `:ro` policy/lock mounts, and bound `X-Guard-Token` fields ([`docs/RED_TEAM.md`](../docs/RED_TEAM.md)).
- **Locust load benchmark (`P4-C`):** `4,805` requests, **`0` errors**, `332.05 req/s`, `p50 = 16.0 ms`, **`p95 = 37.00 ms`** (`< 50 ms` target), `p99 = 68.0 ms` ([`results/bench.json`](../results/bench.json), [`docs/PERF.md`](../docs/PERF.md)), with `12,047` hash-chained `audit_log` rows verified intact.
- **Dual dashboards (`P4-D`):**
  - **Bank Managers Center (`http://localhost:8501`):** [`dashboard/app.py`](../dashboard/app.py) — English LTR SOC UI, KPI strip, decision breakdown, single-operator sequential breaker-reset votes, review queue actions, audit chain viewer.
  - **Attacker Console (`http://localhost:8502`):** [`dashboard/attacker_app.py`](../dashboard/attacker_app.py) — `rogue` container health badge, attack launcher (`guard` mTLS vs. `signer` Legacy), presets (`No-Approval ×5`, `Smurfing ×10`, `SWIFT 150k`), XSS-escaped live response feed.
- **Security hardening:**
  - 4-network Compose split (`guard_internal`, `attest_internal`, `signer_internal` marked `internal: true`), isolated `guard_redis` with ACLs, least-privilege Postgres `LOGIN` roles (`bank_app`, `guard_app`, `dashboard_ro`), and pinned `tecnativa/docker-socket-proxy:0.3.0`.
  - `_verify_admin()` (`X-Proxy-Secret` + `GUARD_ADMIN_TOKEN`), DB `employees.role` enforcement, and `body.scope` wiring on `/review` and `/breaker/reset` in [`guard/api_review.py`](../guard/api_review.py).
  - Nginx upstream `keepalive 32` and `ssl_session_cache` in [`infra/nginx/guard.conf`](../infra/nginx/guard.conf).

---

## 2. Task-by-Task Summary

| Task | Role | Status | Key Files |
| --- | --- | --- | --- |
| `P4-A` | `SEC-4` | `PASS` | `scripts/{run_baseline,run_guarded,run_all_scenarios,report}.py`, `results/{baseline.json,guarded.json,scenarios.xml,metrics.md}` |
| `P4-B` | `SEC-4` | `PASS` | `tests/redteam/test_redteam.py`, `docs/RED_TEAM.md`, `docker-compose.yml` |
| `P4-C` | `SEC-3` | `PASS` | `tests/load/locustfile.py`, `scripts/bench.py`, `infra/nginx/guard.conf`, `results/bench.json`, `docs/PERF.md` (`p95 = 37.00 ms < 50 ms`) |
| `P4-D` | `AI-1` | `PASS` | `dashboard/{app.py,attacker_app.py,Dockerfile}`, `dashboard/components/{helpers.py,styles.py}`, `tests/unit/test_dashboards.py` |
| `P4-E` | `AI-3` | `PASS` | `guard/anomaly/evaluate.py` (`ai_eval.json`), `tests/unit/test_numbers_consistency.py` |
| `P4-F` | `SEC-1`/`SEC-2` | `PASS` | `docs/ARCHITECTURE.md`, `docs/DECISIONS.md`, `README.md` |
| `P4-G` | `AI-2` | `PASS` | `scripts/clean_run.sh`, `docs/OFFLINE.md`, `Makefile` |

---

## 3. Verified Metrics (`results/metrics.md`)

| Metric | Target | Measured | Status | Source |
| --- | --- | --- | --- | --- |
| Loss ratio vs. legacy baseline | `< 1%` | **`0.00%`** (baseline: `46/50` accepted, `3,031,756.186 JOD` loss; guarded: `3,530,494.679 JOD` protected, `0.000 JOD` loss) | **`PASS`** | `baseline.json` + `guarded.json` |
| Detection time | `< 5 s` | **`0.5720 s`** (vs `~2.5 h` manual Binance stop) | **`PASS`** | `guarded.json` |
| Normal HOLD rate (`day_14`) | `< 0.5%` | **`0.25%`** (`7,747` chains; collusion detection: **`100.0%`**, `50/50`; smurfing: **`0.9998`**; model `p50/p95`: `0.18 / 0.29 ms`) | **`PASS`** | `ai_eval.json` |
| `/authorize` `p95` latency (Locust) | `< 50 ms` | **`37.00 ms`** (`332.05 req/s`, `0` errors across `4,805` requests) | **`PASS`** | `bench.json` |

---

## 4. Verification Results

| Check | Result | Details |
| --- | --- | --- |
| `python scripts/run_baseline.py --duration 5 --rate 10 --seed 42` (`legacy`) | `PASS` | `46/50` accepted, `3,031,756.186 JOD` loss |
| `python scripts/run_guarded.py --duration 5 --rate 10 --seed 42` (`guarded`) | `PASS` | `BLOCK: 50/50`, `3,530,494.679 JOD` protected, `0.5720 s` |
| `python scripts/bench.py` | `PASS` | `4,805` requests, `0` errors, `p50 = 16.0 ms`, `p95 = 37.00 ms`, `332.05 req/s` |
| `audit_log` hash-chain verification | `PASS` | `OK 12,047 rows` intact |
| `python scripts/run_all_scenarios.py` | `PASS` | `13/13` passed (`results/scenarios.xml`) |
| `python scripts/report.py` + `pytest tests/unit/test_numbers_consistency.py` | `PASS` | All metrics & doc-drift checks green |
| `pytest tests/redteam -v` | `PASS` | `7/7` red-team attempts blocked |
| `python -m ruff check . && python -m ruff format --check .` | `PASS` | Zero lint or format errors |

---

## 5. Status of EGM Goldfish Follow-Ups

1. **4-network segmentation (`guard_internal`, `attest_internal`, `signer_internal` marked `internal: true`):** **DONE** and verified by `tests/redteam/test_redteam.py` Attempt #1.
2. **Operator authentication on `/review` and `/breaker/reset` + `body.scope` wiring:** **DONE** in `guard/api_review.py` (`_verify_admin`, `employees.role`, `breaker.reset(..., scope=body.scope)`).
3. **Seeded attacker beneficiaries & non-zero legacy `baseline.json` `loss_jod`:** **DONE** (`3,031,756.186 JOD` loss, `0.00%` loss ratio).
4. **Re-profile `/authorize` under `p95 < 50 ms`:** **DONE** (`37.00 ms` at `332.05 req/s`, `0` errors, with intact hash-chained `audit_log`).
