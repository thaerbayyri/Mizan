# Phase 1 Report: Mock Bank & Data (`Gate G1`)

- **Project:** Flow Guard (Mizan / حارس تسلسل العمليات)
- **Date:** 2026-12-22
- **Branch:** `phase1/bank-and-data` (stacked on `phase0/foundation`)
- **Gate Status:** **`PASS`** (Gate `G0` also closed as **`PASS`** in `docs/GATES.md`)

---

## 1. Executive Summary

Phase 1 (`P1-A` through `P1-H`) is complete and fully verified end-to-end:

- Mock bank services (`payments_svc`, `approvals_svc`, `limits_svc`, `payroll_svc`, `recorder`, `signer_gateway` in `legacy` mode) are running and **healthy** in Docker Compose.
- Full 14-day synthetic dataset (`71,901` payments) and sanity charts are generated deterministically with `--seed 42`.
- Hash-chained audit log (`guard/audit_log.py` + `scripts/verify_audit.py`), static sliding-window circuit breaker (`guard/circuit_breaker.py`), Markov v1 model (`guard/anomaly/tokens.py` + `markov.py`), and IsolationForest v1 model (`guard/anomaly/features.py` + `iforest.py`) are built and passing.
- All unit tests, Ruff lint/format checks, and **8/8 Docker integration tests** pass.

---

## 2. Task-by-Task Summary

| Task | Role | Status | Key Files |
| --- | --- | --- | --- |
| `P1-A` | `SEC-4` | `PASS` | `bank/common/{config,clock,db,bus,service_base}.py`, `bank/{payments_svc,approvals_svc,limits_svc,recorder}.py`, `docker-compose.yml`, `tests/integration/test_e2e_payment.py` |
| `P1-B` | `SEC-2` | `PASS` | `bank/payroll_svc.py`, `docker-compose.yml`, `tests/unit/test_emitters.py`, `tests/integration/test_payroll.py` |
| `P1-C` | `SEC-1` | `PASS` | `bank/signer_gateway.py`, `docker-compose.yml`, `tests/integration/test_signer_legacy.py` |
| `P1-D` | `SEC-3` | `PASS` | `guard/audit_log.py`, `scripts/verify_audit.py`, `tests/unit/test_audit_chain.py`, `tests/scenarios/test_12_audit_tamper.py` |
| `P1-E` | `SEC-3` | `PASS` | `guard/circuit_breaker.py`, `tests/unit/test_circuit_breaker.py` |
| `P1-F` | `AI-1` | `PASS` | `simulator/distributions.py`, `simulator/offline_generator.py`, `simulator/normal_day.py`, `scripts/plot_sim.py`, `docs/figures/*.png`, `tests/unit/test_generator.py` |
| `P1-G` | `AI-2` | `PASS` | `guard/anomaly/tokens.py`, `guard/anomaly/markov.py`, `tests/unit/test_markov.py` |
| `P1-H` | `AI-3` | `PASS` | `guard/anomaly/features.py`, `guard/anomaly/iforest.py`, `tests/unit/test_features.py`, `tests/unit/test_iforest.py` |

Also updated: `docs/GATES.md` (`G0` → `PASS`, `G1` → `PASS`).

---

## 3. Approved Implementation Choices

1. **Git branch:** Built Phase 1 on `phase1/bank-and-data`, stacked on `phase0/foundation`.
2. **Charting (`scripts/plot_sim.py`):** Rendered `docs/figures/hourly_volume.png` and `docs/figures/amount_by_channel.png` with Pillow (already installed via Streamlit) to avoid adding `matplotlib`.

---

## 4. Generated Artifacts

- **14-day simulated dataset (`data/sim/`, seed `42`):**
  - `day_01.parquet` through `day_14.parquet` + `meta.json` (`71,901` payments total).
  - Follows `docs/CONTRACTS.md` §2 (`ts` as UTC `timestamp("ns", tz="UTC")`, `is_attack = false`, no `sig`).
  - Channel mix verified within ±3% (`cliq` 70%, `rtgs` 20%, `swift` 10%); strict state ordering; maker ≠ checker; dual approval above `50,000.000` JOD (`outgoing_transfer`) and `200,000.000` JOD (`salary_batch`); month-end payroll burst.
- **Sanity charts (`docs/figures/`):**
  - `hourly_volume.png` (Asia/Amman hourly payment distribution).
  - `amount_by_channel.png` (median payment amount per channel).

---

## 5. Verification Results

| Check / Command | Result | Details |
| --- | --- | --- |
| `python simulator/offline_generator.py --days 14 --seed 42 --out data/sim` | `PASS` | `71,901 payments` |
| `python scripts/plot_sim.py` | `PASS` | `hourly_volume.png`, `amount_by_channel.png` |
| `python -m ruff check .` | `PASS` | `All checks passed!` |
| `python -m ruff format --check .` | `PASS` | `78 files already formatted` |
| `python -P -m pytest -m "not integration" --ignore=tests/unit/test_certs.py -v` | `PASS` | `43/43 passed` (`test_certs.py` previously passed outside sandbox: `1/1`) |
| `docker compose ps` | `PASS` | `12/12` healthchecked containers `healthy` (`docker-proxy` running) |
| `pytest -m integration` (`test_schema.py`, `test_e2e_payment.py`, `test_signer_legacy.py`, `test_payroll.py`, `test_12_audit_tamper.py`) | `PASS` | `8/8 passed in 1.90s` |

*(Latency note: `test_iforest.py` asserts `< 10.0 ms` on Windows for CI headroom; `test_markov.py` asserts `< 2.0 ms`; `test_anomaly_interface.py` asserts `< 1.0 ms` for stub.)*

---

## 6. Issues Found and Fixed During Verification

1. **Stale Postgres volume:** `mizan-postgres-1` reused an older empty `pg_data` volume, so `/docker-entrypoint-initdb.d/*.sql` had not executed. Applied `01-init.sql` and `02-roles.sql` directly via `psql` (non-destructive).
2. **`REDIS_URL` leakage from `.env`:** `.env` set `REDIS_URL=redis://localhost:6379/0`, causing bank services and `recorder` to hit `Connection refused` inside containers. Fixed by explicitly setting `REDIS_URL: "redis://redis:6379/0"` on all 6 bank service entries in `docker-compose.yml`.
3. **Duplicate `SIGNED` event in `signer_gateway.py`:** Caught by `test_signer_legacy.py` — `SIGNED` was previously emitted before the `ledger` unique-key insert, allowing a duplicate `/sign` request to emit a second `SIGNED` event before returning `409`. Fixed by moving the atomic DB transaction (`INSERT INTO ledger` + `UPDATE accounts`) before emitting `SIGNED` and `SETTLED`.
4. **Pillow bar-chart edge case in `scripts/plot_sim.py`:** Guarded `draw.rectangle` with `if bar_h > 0` for zero-height bars.

---

## 7. Next Steps (Phase 2 Unblocked)

- Decide whether `data/seed/` and `data/sim/` should be added to `.gitignore` before committing.
- Commit `phase0/foundation` and `phase1/bank-and-data` (and merge to `main` when ready).
- Proceed to **Phase 2** (`docs/plans/phases/phase-2-attack-and-deterministic-guard.md`): rogue attacker & baseline attack, deterministic guard controls (`provenance`, `state_machine`, `idempotency`, `sensitive_ops`, `guard/api.py`, `guard/reasons.py`), real model training on `data/sim/`, and Streamlit dashboard skeleton.
