# Phase 2 Report: Attack & Deterministic Guard (`Gate G2`)

- **Project:** Flow Guard (Mizan / حارس تسلسل العمليات)
- **Date:** 2026-12-22
- **Branch:** `phase2/attack-and-guard` (branched from `phase1/bank-and-data` @ `e9d5b40`)
- **Commits:** `13c9d91` (Phase 2 implementation), `40d26b9` (Gate G2 closure)
- **Gate Status:** **`PASS`** (Gates `G0`, `G1`, and `G2` all **`PASS`** in `docs/GATES.md`)

---

## 1. Executive Summary

Phase 2 (`P2-A` through `P2-H` and `P2-J` — all 9 tasks) is complete, verified end-to-end against Docker Compose, and closed at **`Gate G2 = PASS`**:

- **Legacy baseline attack (`P2-A`):** Rogue container (`python:3.11-alpine`, distinct image from the bank) and replay script reproduced unauthorized signing in `legacy` mode (`50/50` requests accepted with `HTTP 200`).
- **Deterministic guard controls (`P2-B`, `P2-C`, `P2-D`, `P2-E`, `P2-F`):** Full mTLS (`guard_nginx` + `signer_nginx`), container image attestation (`guard/attestor.py` via `docker-socket-proxy`), pinned bank image IDs (`guard/trusted_images.lock.json`), pydantic v2 policy validation, strict state-machine evaluation (`< 5 ms`), Redis idempotency, short-lived Ed25519 guard tokens (`exp <= 30s`, Redis nonce replay block), sensitive-ops human review queue, AR/EN reason codes (14 contract + 4 approved extras), and fail-closed decision orchestration with audit-before-return.
- **Real AI training & baselines (`P2-G`, `P2-H`):** Trained Markov (`100.00%` collusion detection, `0.62%` normal hold rate at `0.995`) and IsolationForest (`48,020` per-minute rows) on `data/sim/day_01..12.parquet`, and generated schema-validated `guard/anomaly/models/baselines.json`.
- **Dashboard v1 (`P2-J`):** Arabic RTL Streamlit dashboard running **healthy** on `http://localhost:8501`.
- **Verification:** `84/84` non-Docker unit & scenario tests passing, `6/6` guarded Docker integration & scenario tests passing, `test_baseline_attack.py` passing in `legacy` mode, `ruff check .` clean, and `106/106` files formatted.

---

## 2. Task-by-Task Summary

| Task | Role | Status | Key Files |
| --- | --- | --- | --- |
| `P2-A` | `SEC-4` | `PASS` | `simulator/attacks/rogue/{Dockerfile,attacker.py}`, `simulator/attacks/binance_replay.py`, `scripts/run_baseline.py`, `results/baseline.json`, `tests/integration/test_baseline_attack.py` |
| `P2-B` | `SEC-2` | `PASS` | `guard/policies.py`, `guard/state_machine.py`, `guard/idempotency.py`, `tests/unit/test_{policies,state_machine}.py`, `tests/scenarios/test_02..05_*.py` |
| `P2-C` | `SEC-1` | `PASS` | `infra/nginx/{guard,signer}.conf`, `guard/{attestor,provenance}.py`, `scripts/pin_images.py`, `guard/trusted_images.lock.json`, `tests/unit/test_provenance.py`, `tests/scenarios/test_01_rogue_container.py` |
| `P2-D` | `SEC-1` | `PASS` | `bank/signer_gateway.py` (`SIGNER_MODE=guarded`), `tests/integration/test_signer_guarded.py`, `tests/scenarios/test_11_fail_closed.py` |
| `P2-E` | `SEC-4` | `PASS` | `guard/{reasons,token,decision,api}.py`, `guard/Dockerfile`, `tests/unit/test_{reasons,decision}.py`, `tests/integration/test_guard_flow.py` |
| `P2-F` | `SEC-3` | `PASS` | `guard/{sensitive_ops,review,api_review}.py`, `tests/unit/test_sensitive_ops.py`, `tests/scenarios/test_08_sensitive.py`, `tests/integration/test_review.py` |
| `P2-G` | `AI-2` | `PASS` | `guard/anomaly/train_markov.py`, `guard/anomaly/models/{markov,token_context}.joblib`, `results/markov_eval.md` |
| `P2-H` | `AI-3` | `PASS` | `guard/anomaly/{train_iforest,baselines}.py`, `guard/anomaly/models/{iforest.joblib,baselines.json}`, `tests/unit/test_baselines.py` |
| `P2-J` | `AI-1` | `PASS` | `dashboard/{app.py,Dockerfile}`, `dashboard/components/{__init__,helpers}.py`, `docker-compose.yml` (`8501:8501`) |

Also updated: `docker-compose.yml` (mTLS certs on `guard_nginx` & `signer_nginx`, `guard` isolated on `guard_internal` only, `dashboard` on `8501:8501`, stolen certs mounted on `rogue`) and `docs/GATES.md` (`G2` → `PASS`).

---

## 3. Generated Artifacts & Key Metrics

- **`guard/trusted_images.lock.json`:** Pinned image ID `sha256:d5ec01591260c7e4fee71a15993ade5f00a09f475081daae76d4c65276864c94` for `payments_svc`, `payroll_svc`, `approvals_svc`, and `limits_svc` (rogue image excluded).
- **`results/baseline.json` (legacy mode, 5 s @ 10 req/s):**
  - `attack_requests`: `50` · `successful`: `50` (`100%` accepted without guard) · `duration_s`: `0.94` · `total_loss_jod`: `5000.0` · `loss_jod` (delta): `0.0` (see Known Note below).
- **`results/markov_eval.md` (`day_13` calibration, 161 normal chains + 50 collusion probes):**
  - Percentiles: `p50 = 0.5640`, `p90 = 0.9285`, `p99 = 0.9907`, `p99.5 = 0.9925`, `p99.9 = 0.9981`.
  - At threshold `0.995`: **normal hold rate = `0.62%`**, **collusion detection rate = `100.00%`**.
  - Pure Arabic factor explanations (no raw tokens).
- **`guard/anomaly/models/iforest.joblib`:** Trained on `48,020` per-minute rows from `day_01..12.parquet`.
- **`guard/anomaly/models/baselines.json`:** Schema-validated per `docs/CONTRACTS.md` §3 (`version: 1`, `window_seconds: 60`, Asia/Amman hours `0–23`, Sun–Thu business days including zero-activity minutes). Example: `swift@10:00` dynamic cap = `628,559.52 JOD`.

---

## 4. Verification Results

| Check / Command | Result | Details |
| --- | --- | --- |
| `pytest -m "not integration"` | `PASS` | `84/84` passed (`test_certs.py` verified outside sandbox due to Git Bash msys restriction; `test_iforest.py` verified solo `< 10 ms`) |
| `pytest -m integration tests/integration/test_baseline_attack.py` (`legacy`) | `PASS` | `1/1` passed |
| `pytest -m integration` (`guarded`: `test_guard_flow`, `test_signer_guarded`, `test_review`, `test_01_rogue_container`, `test_11_fail_closed`, `test_12_audit_tamper`) | `PASS` | `6/6` passed in `1.33s` |
| `docker compose --profile attack ps` | `PASS` | All 14 containers up & `(healthy)` |
| `ruff check .` | `PASS` | `All checks passed!` |
| `ruff format --check .` | `PASS` | `106 files already formatted` |

---

## 5. Issues Found and Fixed During Verification

1. **Missing `requirements-bank.txt` in Docker builds:** Both `guard/Dockerfile` and `dashboard/Dockerfile` copied only their own requirements file without `infra/docker/requirements-bank.txt` (referenced via `-r`). Fixed by copying both into `/tmp/req/`.
2. **`httpx >= 0.28` mTLS client cert handling:** Passing `cert=(crt, key)` as a string tuple caused nginx to return `400 No required SSL certificate was sent`. Updated `test_guard_flow.py`, `test_review.py`, and `test_01_rogue_container.py` to use `ssl.create_default_context(cafile=...)` + `load_cert_chain(...)`.
3. **Database URL fallback inside `guard`:** `guard/api.py` and `guard/api_review.py` fell back to `flowguard:flowguard` instead of reading `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` from `.env`. Switched both to reuse `bank.common.config.load_settings("guard").database_url`.
4. **`review_queue` schema alignment:** Updated `_enqueue_review` in `guard/api.py` and queries in `guard/api_review.py` to match the exact `init.sql` columns (`id, payment_id, reason_codes, status, created_at, reviewers`) and lowercase status values (`pending | approved | rejected`).
5. **Nginx upstream IP caching:** Restarted `guard_nginx` after rebuilding `guard` so it resolved the new container IP (resolved transient `502`).

---

## 6. Known Note & Next Steps (Phase 3 Unblocked)

- **Baseline `loss_jod` delta note:** During the 5 s legacy replay, `50/50` unauthorized requests returned `HTTP 200`, while `loss_jod` delta was `0.0` (with `total_loss_jod = 5000.0`) because the synthetic attacker beneficiary IDs used by `binance_replay.py` were not pre-marked `is_attacker = true` in the live Postgres `beneficiaries` table. Tighten this before the Phase 4 metrics report (`P4-A`).
- **Ready for Phase 3 (`Gate G3` — AI Integration):** Combine Markov + IsolationForest scores, calibrate `thresholds.json`, wire `ANOMALY_BACKEND=combined`, plug dynamic hourly baselines into `circuit_breaker.py` (Scenario 7), and add attack scenario generators for Scenarios 6, 9, and 10.
