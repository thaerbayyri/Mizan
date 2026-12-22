# Phase 3 Report: AI Integration (`Gate G3`)

- **Project:** Flow Guard (Mizan / حارس تسلسل العمليات)
- **Date:** 2026-12-23
- **Branch:** `phase3/ai-integration` (branched from `phase2/attack-and-guard` @ `50e3df1`)
- **Gate Status:** **`PASS`** (Gates `G0`, `G1`, `G2`, and `G3` all **`PASS`** in `docs/GATES.md`)

---

## 1. Executive Summary

Phase 3 (`P3-A` through `P3-F` — all 6 tasks) is complete and verified end-to-end:

- **Combined AI backend (`P3-B`):** `guard/anomaly/combined.py` blends Markov + IsolationForest **without `pandas`** on the hot path, emits at most 3 pure Arabic `top_factors`, and is HOLD-only (`UNUSUAL_SEQUENCE`).
- **Threshold calibration & evaluation (`P3-B`, `P3-C`):** Calibrated `guard/anomaly/models/thresholds.json` on `day_13`, evaluated on held-out `day_14` plus Scenarios 6 & 9 (`results/ai_eval.md`).
- **Dynamic circuit breaker (`P3-D`):** Added `DynamicThresholdsProvider` reading `guard/anomaly/models/baselines.json` (Asia/Amman hour, `sum_mean + k * sum_std`, static fallback) and wired it into `guard/api.py`.
- **Attack scenario generators (`P3-E`):** Added deterministic generators for Scenario 6 (smurfing burst) and Scenario 9 (collusion chains) in `simulator/attacks/scenarios.py`.
- **Live Docker integration (`P3-F`):** `guard` runs with `ANOMALY_BACKEND=combined` and read-only `guard/anomaly/models:/app/guard/anomaly/models:ro`. `GET /health` returns **`200 {'status': 'ok', 'redis': True, 'postgres': True, 'policy_loaded': True, 'model_degraded': False}`**.
- **All 12 scenarios (`01`–`12`) GREEN.**

---

## 2. Task-by-Task Summary

| Task | Role | Status | Key Files |
| --- | --- | --- | --- |
| `P3-A` | `AI-2` | `PASS` | `tests/scenarios/test_09_collusion.py` (Markov part: `< 2 ms`, score `>= 0.99`, Arabic factors) |
| `P3-B` | `AI-3` | `PASS` | `guard/anomaly/combined.py`, `guard/anomaly/train.py`, `guard/anomaly/models/thresholds.json`, `docker-compose.yml` |
| `P3-C` | `AI-3` | `PASS` | `guard/anomaly/evaluate.py`, `results/ai_eval.md`, `tests/scenarios/test_06_smurfing.py`, `tests/scenarios/test_09_collusion.py`, `tests/scenarios/test_10_ai_hold_only.py` |
| `P3-D` | `SEC-3` | `PASS` | `guard/circuit_breaker.py` (`DynamicThresholdsProvider`), `guard/api.py`, `guard/api_review.py`, `tests/scenarios/test_07_velocity_burst.py` |
| `P3-E` | `AI-1` | `PASS` | `simulator/attacks/scenarios.py`, `tests/unit/test_scenario_generators.py` |
| `P3-F` | `SEC-4` | `PASS` | `docker-compose.yml`, `docs/GATES.md`, live Docker health & integration verification |

---

## 3. Evaluation Metrics (`results/ai_eval.md`)

- **Held-out normal chains (`day_14`):** `155`
- **Normal HOLD rate (`day_14`):** **`1.29%`** (2/155 chains; down from `3.87%` before tuning)
- **Scenario 9 (Collusion detection):** **`100.0%`** (`50/50`)
- **Combined latency (`p50` / `p95`, Windows CPU):** `10.87 ms` / `18.46 ms` (no `pandas` on hot path)
- **Scenario 6 (Smurfing burst):** score `0.2590` (payroll burst minutes in `day_01..12` set a high raw `sum_jod` ceiling; dynamic breaker catches rapid bursts via `P3-D` / Scenario 7)
- **Calibrated thresholds (`guard/anomaly/models/thresholds.json`):** `w_markov = 0.6`, `w_iforest = 0.4`, `markov_threshold = 0.995`, `combined_threshold = 0.9895`

---

## 4. Verification Results

| Check / Command | Result | Details |
| --- | --- | --- |
| `python -m guard.anomaly.train` | `PASS` | `guard/anomaly/models/thresholds.json` written |
| `python -m guard.anomaly.evaluate` | `PASS` | `results/ai_eval.md` written |
| `pytest -m scenario -k "02..10"` | `PASS` | `10/10` passed in `3.99s` |
| `GET https://localhost:8443/health` (mTLS) | `PASS` | `200 ok`, `model_degraded: false` |
| `pytest -m integration` (`guard_flow`, `signer_guarded`, `review`, `01`, `11`, `12`) | `PASS` | `6/6` passed in `1.39s` |

---

## 5. Next Steps (Phase 4 Unblocked)

- **`P4-A` (`SEC-4`):** Seed attacker beneficiaries in live Postgres, run guarded attack comparison & `scripts/report.py` → `results/metrics.md`.
- **`P4-B` (`SEC-4`):** Red-team bypass tests → `docs/RED_TEAM.md`.
- **`P4-C` (`SEC-3`):** Locust load benchmark (`p95 < 50 ms`).
- **`P4-D` (`AI-1`):** Final Arabic RTL dashboard views (breaker panel + audit viewer).
- **`P4-E` (`AI-3`):** Automated numbers-consistency check across docs/results.
- **`P4-F` (`SEC-1`/`SEC-2`):** Architecture & decisions docs.
- **`P4-G` (`AI-2`):** Clean offline run verification.
