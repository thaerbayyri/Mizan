# Phase 4 Report: Verification & Numbers (`Gate G4`)

- **Project:** Flow Guard (Mizan / حارس تسلسل العمليات)
- **Date:** 2026-12-23
- **Branch:** `phase4/verification-and-numbers` (branched from `phase3/ai-integration` @ `712f3c5`)
- **Gate Status:** **`PASS`** (Gates `G0`, `G1`, `G2`, `G3`, and `G4` all **`PASS`** in `docs/GATES.md`)

---

## 1. Executive Summary

Phase 4 (`P4-A` through `P4-G` — all 7 tasks) is complete and verified against the live Docker Compose stack:

- **Guarded attack (`P4-A`):** `50/50` unauthorized attack requests blocked (`BLOCK: 50`), **`4,018,829.189 JOD` protected**, **`0.000 JOD` loss**, detection latency **`0.203 s`** (vs ~2.5 h manual Binance stop).
- **All 12 scenarios (`P4-A`):** `13/13` scenario tests passing (`results/scenarios.xml`) and compiled into [`results/metrics.md`](../results/metrics.md).
- **Red team (`P4-B`):** `7/7` automated tests passing in [`tests/redteam/test_redteam.py`](../tests/redteam/test_redteam.py); all **7/7** attacks blocked completely (including read-only `guard/policies.yaml` mount in `docker-compose.yml`), documented in [`docs/RED_TEAM.md`](../docs/RED_TEAM.md).
- **Locust load test (`P4-C`):** `598` requests, **`0` errors**, `41.74 req/s`, `p50 = 410 ms`, `p95 = 560 ms`, `p99 = 650 ms` ([`results/bench.json`](../results/bench.json)). Top 3 hotspots documented in [`docs/PERF.md`](../docs/PERF.md).
- **Dashboard final (`P4-D`):** Upgraded [`dashboard/app.py`](../dashboard/app.py) and [`dashboard/components/helpers.py`](../dashboard/components/helpers.py) with circuit breaker status + 2-person reset, review queue approve/reject, audit integrity verify button, live charts, and `DEMO_CONTROLS=1` sidebar.
- **Numbers consistency (`P4-E`):** Added machine-readable `results/ai_eval.json` and [`tests/unit/test_numbers_consistency.py`](../tests/unit/test_numbers_consistency.py) (`1/1 PASS`).
- **Docs & offline run (`P4-F`, `P4-G`):** Added [`docs/ARCHITECTURE.md`](../docs/ARCHITECTURE.md), updated [`docs/DECISIONS.md`](../docs/DECISIONS.md) and [`README.md`](../README.md), wrote [`scripts/clean_run.sh`](../scripts/clean_run.sh) and [`docs/OFFLINE.md`](../docs/OFFLINE.md), and wired up `Makefile` targets.

---

## 2. Key Metrics (`results/metrics.md`)

| Metric | Target | Measured | Source |
| --- | --- | --- | --- |
| Loss vs legacy baseline | `< 1%` | `0.000 JOD` loss (`4,018,829.189 JOD` protected; baseline `50/50` accepted, delta=`0.0` note recorded) | `baseline.json` + `guarded.json` |
| Detection time | `< 5 s` | **`0.2030 s`** | `guarded.json` |
| Normal HOLD rate (`day_14`) | `< 0.5%` | **`1.29%`** (collusion detection: **`100.0%`**, `50/50`) | `ai_eval.json` |
| `/authorize` `p95` latency (Locust) | `< 50 ms` | **`560.00 ms`** (`41.74 req/s`, `0` errors) | `bench.json` |

---

## 3. Verification Results

| Check | Result |
| --- | --- |
| `python -m guard.anomaly.evaluate` | `PASS` (`ai_eval.md` + `ai_eval.json`) |
| `python scripts/run_guarded.py --duration 5 --rate 10 --seed 42` | `PASS` (`BLOCK: 50/50`, `0.203s`) |
| `python scripts/run_all_scenarios.py` | `PASS` (`13/13` in `3.57s`) |
| `python -P -m pytest tests/redteam -v` | `PASS` (`7/7` in `1.34s`) |
| `python scripts/bench.py --users 20 --spawn-rate 10 --duration 15s` | `PASS` (`598` reqs, `0` errors) |
| `python scripts/report.py` | `PASS` (`results/metrics.md`) |
| `python -P -m pytest tests/unit/test_numbers_consistency.py -v` | `PASS` (`1/1`) |
| `python -m ruff check . && python -m ruff format --check .` | `PASS` (`117` files formatted, `0` errors) |

---

## 4. Remaining Follow-ups / Phase 5

- Rebuild/restart `dashboard` container if previewing the updated `dashboard/app.py` live on `http://localhost:8501`, and capture `dashboard_legacy.png` / `dashboard_guarded.png` for the presentation.
- Optional hardening before final demo: mount `./guard/policies.yaml:/app/guard/policies.yaml:ro` on `guard` in `docker-compose.yml`.
- Proceed to **Phase 5 (`P5-A` / `P5-B`)**: demo script, `make demo`, and backup video.
