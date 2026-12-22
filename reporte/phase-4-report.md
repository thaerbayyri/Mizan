# Phase 4 Report: Verification, Numbers & Dual Dashboards (`Gate G4`)

- **Project:** Flow Guard (Mizan / حارس تسلسل العمليات)
- **Date:** 2026-12-23
- **Branch:** `fix/egm-review-phase4-dashboards` (includes `phase4/verification-and-numbers` + `phase5/demo` dual dashboards + EGM Goldfish review fixes)
- **Key Commits:**
  - `72f60fd` — `phase4: complete verification, red-team, Locust bench, dashboard, docs, and close Gate G4`
  - `ccd150a` — `dashboard: fix audit log DB URL, verify_database import, and chart orientation`
  - `2246005` — `dashboard: redesign Arabic RTL SOC UI with tabs and semantic tokens`
  - `fa6aca3` — `dashboard: ship exact redesigned SOC UI with SVG loss chart and progress bars`
  - `f8a46f4` — `dashboard: fix RTL SVG legend clipping`
  - `85f4a77` — `dashboard: split into Bank Managers (:8501) and Attacker Console (:8502) with live rogue mTLS fix`
  - `fdfeb03` — `fix: resolve EGM Goldfish review findings across Phase 4 scripts, tests, and dual dashboards`
- **Gate Status:** **`CONDITIONAL PASS`** — All 12 scenarios (`13/13`), red-team tests (`7/7`), consistency checks, and dual-dashboard live tests pass. Three performance/accuracy targets did not meet original thresholds and are disclosed plainly in Section 3.

---

## 1. Executive Summary

Phase 4 (`P4-A` through `P4-G`), the dual-dashboard split, and all code-level EGM Goldfish review remediations are complete and verified:

- **Guarded attack (`P4-A`):** `50/50` unauthorized requests blocked (`BLOCK: 50`), **`4,018,829.189 JOD` protected**, **`0.000 JOD` loss**, detection time **`0.2500 s`** (wall-clock timestamps aligned: `21:57:00.845807` → `21:57:01.099270`).
- **All 12 scenarios (`P4-A`):** `13/13` passing (`results/scenarios.xml`) and compiled into [`results/metrics.md`](../results/metrics.md) using the frozen reason codes from `guard/reasons.py` (`INCOMPLETE_CHAIN`, `BAD_EVENT_SIGNATURE`, `DUPLICATE_SIGN_REQUEST`).
- **Red team (`P4-B`):** `7/7` tests passing in [`tests/redteam/test_redteam.py`](../tests/redteam/test_redteam.py) (including read-only `./guard/policies.yaml:/app/guard/policies.yaml:ro`, dynamic container ID lookup, and tightened Attempt #5 requiring `CHANNEL_FROZEN` or `GLOBAL_FROZEN`).
- **Locust load benchmark (`P4-C`):** `598` requests, **`0` errors**, `41.74 req/s`, `p50 = 410 ms`, `p95 = 560 ms`, `p99 = 650 ms` ([`results/bench.json`](../results/bench.json)). `scripts/bench.py` now fails non-zero if Locust fails or records 0 requests.
- **Dual dashboards (`P4-D` + redesign):**
  - **Bank Managers Center (`http://localhost:8501`):** [`dashboard/app.py`](../dashboard/app.py) — KPI strip (`last 100` labeled explicitly, real `detection_seconds` read from `results/guarded.json`), honest scalar Baseline-vs-Current bar chart SVG, decision breakdown bars, single-operator sequential breaker-reset votes, visible `reviewer_id` input, fixed `POST /review/{id}` and `scope` contracts, explicit `ledger` fallback banner, and `psycopg.Error` handling.
  - **Attacker Console (`http://localhost:8502`):** [`dashboard/attacker_app.py`](../dashboard/attacker_app.py) — `rogue` container health badge, attack launcher (`guard` mTLS vs. `signer` Legacy), validated `amount_jod`, `BLOCK / HOLD / REJECT` KPI breakdown, presets (`No-Approval ×5`, `Smurfing ×10`, `SWIFT 150k`), and XSS-escaped live response feed.
- **Hardening & pooling (`fdfeb03`):**
  - [`simulator/attacks/rogue/attacker.py`](../simulator/attacks/rogue/attacker.py): `ThreadingHTTPServer`, `ssl.SSLContext` mTLS client, 64 KB body cap, JSON validation, fail-closed on missing `CA_CERT`.
  - [`docker-compose.yml`](../docker-compose.yml): pinned `tecnativa/docker-socket-proxy:0.3.0` with `POST: 0, EXEC: 0, VOLUMES: 0, NETWORKS: 0, INFO: 0`.
  - [`guard/api.py`](../guard/api.py): reuses a single `httpx.Client` (`app.state.signer_client`) with `ssl.SSLContext` across `/sign` requests.

---

## 2. Task-by-Task Summary

| Task | Role | Status | Key Files |
| --- | --- | --- | --- |
| `P4-A` | `SEC-4` | `PASS` | `scripts/run_guarded.py`, `scripts/run_all_scenarios.py`, `scripts/report.py`, `results/{guarded.json,scenarios.xml,metrics.md}` |
| `P4-B` | `SEC-4` | `PASS` | `tests/redteam/test_redteam.py`, `docs/RED_TEAM.md`, `docker-compose.yml` |
| `P4-C` | `SEC-3` | `CONDITIONAL` | `tests/load/locustfile.py`, `scripts/bench.py`, `results/bench.json`, `docs/PERF.md` (`p95 = 560 ms` vs `< 50 ms`) |
| `P4-D` | `AI-1` | `PASS` | `dashboard/{app.py,attacker_app.py,Dockerfile}`, `dashboard/components/{helpers.py,styles.py}`, `tests/unit/test_dashboards.py` |
| `P4-E` | `AI-3` | `PASS` | `guard/anomaly/evaluate.py` (`ai_eval.json`), `tests/unit/test_numbers_consistency.py` |
| `P4-F` | `SEC-1`/`SEC-2` | `PASS` | `docs/ARCHITECTURE.md`, `docs/DECISIONS.md`, `README.md` |
| `P4-G` | `AI-2` | `PASS` | `scripts/clean_run.sh` (live-gated red-team check), `docs/OFFLINE.md`, `Makefile` |

---

## 3. Verified Metrics & Unmet Targets (`results/metrics.md`)

| Metric | Target | Measured | Status | Source |
| --- | --- | --- | --- | --- |
| Loss ratio vs. legacy baseline | `< 1%` | `0.00%` (`0.000 JOD` loss; `4,018,829.189 JOD` protected; note: `baseline.json` `loss_jod` delta = `0.0` due to unseeded attacker IDs, `total_loss_jod = 5000.0`) | `PASS` (with baseline caveat) | `baseline.json` + `guarded.json` |
| Detection time | `< 5 s` | **`0.2500 s`** (vs `~2.5 h` manual Binance stop) | `PASS` | `guarded.json` |
| Normal HOLD rate (`day_14`) | `< 0.5%` | **`1.29%`** (collusion detection: **`100.0%`**, `50/50`; model `p50/p95`: `10.75 / 12.71 ms`) | `UNMET TARGET` | `ai_eval.json` |
| `/authorize` `p95` latency (Locust) | `< 50 ms` | **`560.00 ms`** (`41.74 req/s`, `0` errors across `598` requests) | `UNMET TARGET` | `bench.json` |
| Scenario 6 IForest score | Burst flagged | `smurfing_score = 0.259` (`is_anomalous = False`); burst caught by circuit breaker | `KNOWN GAP` | `ai_eval.json` |

---

## 4. Verification Results

| Check | Result | Details |
| --- | --- | --- |
| `python scripts/run_guarded.py --duration 5 --rate 10 --seed 42` | `PASS` | `BLOCK: 50/50`, `4,018,829.189 JOD` protected, `0.25 s` |
| `python scripts/run_all_scenarios.py` | `PASS` | `13/13` passed in `3.56 s` (`results/scenarios.xml`) |
| `python scripts/report.py` | `PASS` | Rebuilt `results/metrics.md` with all unmet targets disclosed |
| `pytest tests/unit/test_dashboards.py tests/unit/test_numbers_consistency.py tests/redteam -v` | `PASS` | `12/12` passed in `2.09 s` |
| `python -m ruff check . && python -m ruff format --check .` | `PASS` | `All checks passed!`, `122 files already formatted` |
| Dual-dashboard live checks (`:8501` & `:8502`) | `PASS` | Both healthy; live `Binance Replay` from `:8502` returned `5/5 BLOCK (Untrusted source)` |

---

## 5. Deferred Follow-Ups (Tracked from EGM Goldfish Review)

1. Network-level segmentation: mark `guard_internal` as `internal: true`, remove `payments_svc`/`payroll_svc`/`rogue`/`attacker_dashboard` from `guard_internal`, and move `docker-proxy` to a dedicated `attest_internal` network.
2. Operator authentication on `/review` and `/breaker/reset`, and wiring `body.scope` through `guard/api_review.py` → `CircuitBreaker.reset()`.
3. Seed attacker beneficiaries (`is_attacker=true`) in live Postgres before re-running `scripts/run_baseline.py` so `baseline.json` records a non-zero `loss_jod` delta.
4. Re-profile and re-benchmark `/authorize` with DB connection pooling and multi-worker `uvicorn`.
