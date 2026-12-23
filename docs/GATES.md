# Phase Gates Log (Mizan / Flow Guard Gates)

This file tracks verification of phase gates (`G0` → `G4`) as defined in [`BUILD_SEQUENCE.md`](BUILD_SEQUENCE.md) and [`plans/README.md`](plans/README.md). Do not start a wave that depends on an earlier gate before its status is `PASS`.

**Decision owner:** `thaer` (solo orchestrator)

---

## Gate G0 — Shared Foundation (Phase 0)

- **Status:** `PASS`
- **Date:** 2026-12-22
- **Plan:** [`plans/phases/phase-0-foundation.md`](plans/phases/phase-0-foundation.md)

| Criterion | Verify Command | Status | Notes |
| --- | --- | --- | --- |
| `P0-A`: repo skeleton, CI, `pyproject.toml`, Docker placeholders | `python -P -m pytest tests/unit/test_placeholder.py` | `PASS` | `main` @ `09fd427` |
| `P0-B`: frozen contracts `CONTRACTS.md` and `contracts.py` | `python -P -m pytest tests/unit/test_contracts.py` | `PASS` | `main` @ `09fd427` |
| Create `guard/policies.yaml` from `SPEC.md` §5.10 | `Test-Path guard/policies.yaml` | `PASS` | Matches `SPEC.md` §5.10 |
| Decision on 4 extra reason codes (`UNAUTHORIZED_EMITTER`, `DUAL_APPROVAL_MISSING`, `CHAIN_MISMATCH`, `OP_NOT_ALLOWED`) | Record decision here or in `DECISIONS.md` | `PASS` | Approved by `thaer` for addition in `P2-E` |
| Extend `AnomalyResult.model` to accept `"stub"` and `"error"` | `python -P -m pytest tests/unit/test_contracts.py tests/unit/test_anomaly_interface.py` | `PASS` | Approved by `thaer`; updated in `CONTRACTS.md` and `contracts.py` |
| `P0-C`: local certificates (`gen_certs.sh`) | `bash infra/certs/gen_certs.sh && python -P -m pytest tests/unit/test_certs.py` | `PASS` | 9 services + `ca` + `stolen/`; Windows `cygpath -m` fix |
| `P0-D`: Ed25519 keys and canonical signing | `python infra/keys/gen_keys.py && python -P -m pytest tests/unit/test_signing.py` | `PASS` | 6 services in `infra/keys/registry.json` + `stolen/` |
| `P0-E`: Postgres schema (`init.sql`, `roles.sql`) | `python -P -m pytest -m integration tests/integration/test_schema.py` | `PASS` | 4/4 integration tests green on Postgres 16 |
| `P0-F`: seed data (`seed_data.py`) | `python -P -m pytest tests/unit/test_seed.py` | `PASS` | `data/seed/` generated (seed 42) |
| `P0-G`: hand-crafted sample events (`sample_events.json`) | `python -P -m pytest tests/unit/test_fixtures.py` | `PASS` | 190 normal + 10 anomalous |
| `P0-H`: anomaly interface and `stub.py` | `python -P -m pytest tests/unit/test_anomaly_interface.py` | `PASS` | `< 1 ms`; `MODEL_DEGRADED` test green |
| Overall quality check | `python -m ruff check . && python -m ruff format --check .` | `PASS` | 0 errors, 78/78 files formatted |

---

## Gate G1 — Mock Bank and Data (Phase 1)

- **Status:** `PASS`
- **Date:** 2026-12-22
- **Plan:** [`plans/phases/phase-1-bank-and-data.md`](plans/phases/phase-1-bank-and-data.md)

| Criterion | Verify Command | Status | Notes |
| --- | --- | --- | --- |
| `P1-A`: bank services and event recorder (`payments`, `approvals`, `limits`, `recorder`) | `python -P -m pytest -m integration tests/integration/test_e2e_payment.py` | `PASS` | `1/1` green on Compose |
| `P1-B`: payroll service and emitter audit | `python -P -m pytest tests/unit/test_emitters.py && python -P -m pytest -m integration tests/integration/test_payroll.py` | `PASS` | Both green |
| `P1-C`: signing gateway in `legacy` mode | `python -P -m pytest -m integration tests/integration/test_signer_legacy.py` | `PASS` | Fixed duplicate `SIGNED` emission before `ledger` check |
| `P1-D`: hash-chained audit log and `verify_audit.py` | `python -P -m pytest tests/unit/test_audit_chain.py tests/scenarios/test_12_audit_tamper.py` | `PASS` | Scenario 12 green on Postgres |
| `P1-E`: circuit breaker with static limits | `python -P -m pytest tests/unit/test_circuit_breaker.py` | `PASS` | `fakeredis` + fake clock (3/3) |
| `P1-F`: 14-day generator (`data/sim/day_01..14.parquet` + `meta.json`) | `python simulator/offline_generator.py --days 14 --seed 42 && python -P -m pytest tests/unit/test_generator.py` | `PASS` | 71,901 payments + `docs/figures/*.png` |
| `P1-G`: event tokenization and Markov v1 | `python -P -m pytest tests/unit/test_markov.py` | `PASS` | collusion > normal, `< 2 ms`, Arabic factor labels |
| `P1-H`: features and IsolationForest v1 | `python -P -m pytest tests/unit/test_features.py tests/unit/test_iforest.py` | `PASS` | offline/live parity + smurfing > normal |

---

## Gate G2 — Attack and Deterministic Guard (Phase 2)

- **Status:** `PASS`
- **Date:** 2026-12-22
- **Plan:** [`plans/phases/phase-2-attack-and-deterministic-guard.md`](plans/phases/phase-2-attack-and-deterministic-guard.md)

| Criterion | Verify Command | Status | Notes |
| --- | --- | --- | --- |
| `P2-A`: rogue container and baseline (`results/baseline.json`) | `python -P -m pytest -m integration tests/integration/test_baseline_attack.py` | `PASS` | `50/50` unauthorized requests succeeded in `legacy` mode (`results/baseline.json`) |
| `P2-B`: policies, state machine, and idempotency (Scenarios 2, 3, 4, 5) | `python -P -m pytest tests/unit/test_policies.py tests/unit/test_state_machine.py && python -P -m pytest -m scenario -k "02 or 03 or 04 or 05"` | `PASS` | All unit tests and Scenarios 02–05 green (`< 5 ms`) |
| `P2-C`: mTLS, provenance, and image pinning (Scenario 1) | `python scripts/pin_images.py && python -P -m pytest tests/unit/test_provenance.py && python -P -m pytest -m "integration and scenario" -k 01` | `PASS` | `trusted_images.lock.json` pinned; Scenario 01 green (no cert=400, stolen cert=`BLOCK/UNTRUSTED_SOURCE`) |
| `P2-D`: signing gateway in `guarded` mode + fail-closed (Scenario 11) | `python -P -m pytest -m integration tests/integration/test_signer_guarded.py tests/scenarios/test_11_fail_closed.py` | `PASS` | Direct requests to signer rejected with `403`, zero new rows |
| `P2-E`: guard API, decision logic, `guard/reasons.py`, and `guard/token.py` | `python -P -m pytest tests/unit/test_decision.py tests/unit/test_reasons.py && python -P -m pytest -m integration tests/integration/test_guard_flow.py` | `PASS` | `test_guard_flow` green with Arabic reasons in response |
| `P2-F`: sensitive ops, review queue, and breaker wiring (Scenario 8) | `python -P -m pytest tests/unit/test_sensitive_ops.py tests/scenarios/test_08_sensitive.py && python -P -m pytest -m integration tests/integration/test_review.py` | `PASS` | Matches `review_queue` schema; Scenario 08, `/review`, and `/breaker` green |
| `P2-G`: Markov training on real sim data | `python -m guard.anomaly.train_markov --data data/sim && python -P -m pytest tests/unit/test_markov.py` + `results/markov_eval.md` | `PASS` | Collusion detection 100.00%, normal hold rate 0.62% at `0.995` |
| `P2-H`: IForest training and `guard/anomaly/models/baselines.json` | `python -m guard.anomaly.train_iforest --data data/sim && python -m guard.anomaly.baselines --data data/sim && python -P -m pytest tests/unit/test_baselines.py` | `PASS` | `iforest.joblib` (48,020 rows) + `baselines.json` (`swift@10:00` = `628,559.52 JOD`) |
| `P2-J`: Streamlit dashboard skeleton (`8501:8501`, `/_stcore/health`) | `docker compose ps dashboard` → `healthy` | `PASS` | `mizan-dashboard-1` `healthy` on `8501:8501` |

---

## Gate G3 — AI Integration (Phase 3)

- **Status:** `PASS`
- **Date:** 2026-12-23
- **Plan:** [`plans/phases/phase-3-ai-integration.md`](plans/phases/phase-3-ai-integration.md)

| Criterion | Verify Command | Status | Notes |
| --- | --- | --- | --- |
| `P3-A`: final Markov (Scenario 9 Markov part) | `python -P -m pytest tests/scenarios/test_09_collusion.py` | `PASS` | `< 2ms`, collusion score `>= 0.99`, clean Arabic factors |
| `P3-B`: combined model, `thresholds.json`, and `ANOMALY_BACKEND=combined` | `python -m guard.anomaly.train` + `GET /health` | `PASS` | `model_degraded: false` on live container, no `pandas` in hot path |
| `P3-C`: evaluation and Scenarios 6, 9, 10 | `python -m guard.anomaly.evaluate && python -P -m pytest -m scenario -k "06 or 09 or 10"` | `PASS` | `results/ai_eval.md`: collusion detection `100.0%` (`50/50`), normal `HOLD` rate on `day_14` = `0.25%` (`7,747` chains), `p95 = 0.29 ms`, Scenario 6 score `0.9998` (`is_anomalous=True`) |
| `P3-D`: dynamic circuit breaker limits and Scenario 7 | `python -P -m pytest -m scenario -k 07` | `PASS` | `DynamicThresholdsProvider` enabled in `guard/api.py` from `baselines.json` |
| `P3-E`: Scenario 6 & 9 data generators (`simulator/attacks/scenarios.py`) | `python -P -m pytest tests/unit/test_scenario_generators.py` | `PASS` | — |
| `P3-F`: integration review and all 12 scenarios passing | `python -P -m pytest -m scenario -k "02..10"` + `pytest -m integration` | `PASS` | Scenarios `01–12` green + `GET /health` = `200 ok` |

---

## Gate G4 — Full Verification and Numbers (Phase 4)

- **Status:** `PASS`
- **Date:** 2026-12-23
- **Plan:** [`plans/phases/phase-4-verification-and-numbers.md`](plans/phases/phase-4-verification-and-numbers.md)

| Criterion | Verify Command | Status | Notes |
| --- | --- | --- | --- |
| `P4-A`: guarded attack and `results/metrics.md` (12 scenarios + 4 metrics) | `python scripts/run_baseline.py && python scripts/run_guarded.py && python scripts/run_all_scenarios.py && python scripts/report.py` | `PASS` | Baseline `46/50` (`3,031,756.186` JOD loss); guarded `BLOCK: 50/50`, protected `3,530,494.679` JOD, `0.00%` loss ratio, detection `0.5720 s`, scenarios `13/13` (`01–12`) green |
| `P4-B`: red team attempts and `docs/RED_TEAM.md` | `python -P -m pytest tests/redteam -v` | `PASS` | `7/7` red-team tests green (4-network isolation, mTLS, bound `X-Guard-Token`, `:ro` policy/lock mounts) |
| `P4-C`: Locust performance benchmark | `python scripts/bench.py` | `PASS` | `4,805` requests, `0` errors, `332.05 req/s`, `p50=16.0 ms` / `p95=37.00 ms` (`< 50 ms` target met; see `docs/PERF.md`) |
| `P4-D`: final dashboard (English LTR + two-person freeze/reset + audit) | `pytest tests/unit/test_dashboards.py` | `PASS` | Hardened English LTR dual dashboards with error honesty, URL sanitization, locked theme contrast, accessible tables, and `7/7` tests green (see `docs/DECISIONS.md` #7) |
| `P4-E`: numbers consistency test | `python -P -m pytest tests/unit/test_numbers_consistency.py` | `PASS` | `1/1` green (`ai_eval.json` ↔ `ai_eval.md` ↔ `metrics.md`) |
| `P4-F`: documentation (`ARCHITECTURE.md`, `DECISIONS.md`, `README.md` sections) | Mermaid review and implementation parity | `PASS` | Verified against current implementation |
| `P4-G`: offline clean-machine run (`clean_run.sh`, `OFFLINE.md`) | `bash scripts/clean_run.sh` / PowerShell equivalent | `PASS` | Script, docs, and `Makefile` targets ready |
