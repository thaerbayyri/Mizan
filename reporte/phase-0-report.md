# Phase 0 Foundation Report (`Gate G0`)

- **Project:** Flow Guard (Mizan / حارس تسلسل العمليات)
- **Date:** 2026-12-22
- **Branch:** `phase0/foundation` (branched from `main` @ `09fd427`)
- **Gate Status:** `IN_PROGRESS` — All local Phase 0 tasks, artifacts, lint checks, and unit tests pass. Only the PostgreSQL integration test (`tests/integration/test_schema.py`) remains pending because Docker Desktop is not currently running.

---

## 1. Executive Summary

Phase 0 (`Pre-wave` + `P0-A` through `P0-H`) establishes the shared foundation required before Phase 1 services and data generation can run in parallel:

- **Completed previously on `main`:** `P0-A` (repository skeleton & Docker placeholders) and `P0-B` (`docs/CONTRACTS.md` & `bank/common/contracts.py`).
- **Completed in this session:** `guard/policies.yaml`, `P0-C` (local mTLS CA & service certificates), `P0-D` (canonical JSON, Ed25519 keys & signing), `P0-E` (PostgreSQL schema & least-privilege roles), `P0-F` (deterministic seed data generator), `P0-G` (hand-designed sample event fixtures), and `P0-H` (anomaly scoring interface & stub).
- **Pending:** Running `tests/integration/test_schema.py` against a live PostgreSQL 16 container once Docker Desktop is started.

---

## 2. Environment Setup

- Created local virtual environment `.venv` using **Python 3.11.9** (`C:\Users\thaer\AppData\Local\Programs\Python\Python311\python.exe`).
- Installed project and dev dependencies via `pip install -e ".[dev]"` (`pytest 9.2.0`, `ruff 0.17.8`, `pydantic 2.14.4`, `cryptography 51.0.1`, `psycopg 3.3.10`, `fastapi`, `scikit-learn`, `pandas`, `pyarrow`, `faker`, `streamlit`, `fakeredis`, `locust`).
- Verified `.env` exists locally (gitignored).

---

## 3. Decisions Approved by `thaer`

1. **`AnomalyResult.model` contract reconciliation:** Extended `AnomalyResult.model` in `docs/CONTRACTS.md` and `bank/common/contracts.py` from `Literal["markov", "iforest", "combined"]` to `Literal["markov", "iforest", "combined", "stub", "error"]` so `P0-H` passes Pydantic validation verbatim.
2. **PostgreSQL roles loading:** Created both `infra/sql/init.sql` and `infra/sql/roles.sql`, and mounted `roles.sql` at `/docker-entrypoint-initdb.d/02-roles.sql:ro` in `docker-compose.yml`.
3. **Extra reason codes for `P2-E`:** Approved adding `UNAUTHORIZED_EMITTER`, `DUAL_APPROVAL_MISSING`, `CHAIN_MISMATCH`, and `OP_NOT_ALLOWED` when implementing `guard/reasons.py` in `P2-E` (recorded in `docs/GATES.md`).
4. **Git strategy:** Built all remaining Phase 0 tasks sequentially on a single branch (`phase0/foundation`) in the main workspace.

---

## 4. Task-by-Task Summary

| Task | Role | Status | Key Files |
| --- | --- | --- | --- |
| `P0-A` | `SEC-4` | `PASS` (prior) | Repo skeleton, CI, `pyproject.toml`, Docker placeholders (`main` @ `09fd427`) |
| `P0-B` | `SEC-4` | `PASS` (prior) | `docs/CONTRACTS.md`, `bank/common/contracts.py`, `tests/unit/test_contracts.py` |
| Pre-wave | `SEC-4` | `PASS` | `guard/policies.yaml` (verbatim from `docs/SPEC.md` §5.10) |
| `P0-C` | `SEC-1` | `PASS` | `infra/certs/gen_certs.sh`, `infra/certs/README.md`, `tests/unit/test_certs.py` |
| `P0-D` | `SEC-2` | `PASS` | `bank/common/canonical.py`, `infra/keys/gen_keys.py`, `bank/common/signing.py`, `infra/keys/registry.json`, `tests/unit/test_signing.py` |
| `P0-E` | `SEC-3` | `PENDING` (DB test) | `infra/sql/init.sql`, `infra/sql/roles.sql`, `docker-compose.yml` (`02-roles.sql` mount), `tests/integration/test_schema.py` |
| `P0-F` | `AI-1` | `PASS` | `simulator/common.py`, `simulator/seed_data.py`, `data/seed/*.json`, `tests/unit/test_seed.py` |
| `P0-G` | `AI-2` | `PASS` | `tests/fixtures/make_samples.py`, `tests/fixtures/sample_events.json`, `tests/unit/test_fixtures.py` |
| `P0-H` | `AI-3` | `PASS` | `guard/anomaly/__init__.py`, `guard/anomaly/stub.py`, `guard/anomaly/README.md`, `tests/unit/test_anomaly_interface.py` |

Also updated: `docs/GATES.md`.

---

## 5. Generated Artifacts & Security Hygiene

- **mTLS Certificates (`infra/secrets/certs/` — gitignored):**
  - Local EC P-256 CA (`ca.key`, `ca.crt`, 825 days).
  - 9 service certificates with `CN=<service_id>`, SAN `DNS:<service_id>, DNS:localhost`, EKU `serverAuth,clientAuth`, and `0600` key permissions: `payments_svc`, `approvals_svc`, `limits_svc`, `payroll_svc`, `guard`, `signer_gateway`, `guard_nginx`, `signer_nginx`, `dashboard`.
  - Demo attack material copied to `infra/secrets/certs/stolen/payments_svc.{key,crt}` (marked intentional for Scenario 1).
- **Ed25519 Signing Keys (`infra/secrets/keys/` — gitignored; public keys committed):**
  - 6 service private keys (PKCS8, mode `0600`): `payments_svc`, `approvals_svc`, `limits_svc`, `payroll_svc`, `guard`, `signer_gateway`.
  - Public keys exported to `infra/keys/registry.json`.
  - Demo attack material copied to `infra/secrets/keys/stolen/payments_svc.pem`.
- **Seed Data (`data/seed/`, seed `42`):**
  - `accounts.json`: 2,000 accounts (1,400 individual, 600 company).
  - `beneficiaries.json`: 5,000 normal beneficiaries + 20 `is_attacker=true` beneficiaries with valid Jordanian IBANs (`^JO[0-9]{2}[A-Z]{4}[0-9]{22}$`).
  - `employees.json` & `maker_checker_pairs.json`: 30 makers, 25 checkers, 5 reviewers, 2 operators; each maker mapped to 2–3 distinct usual checkers (never self).
- **Sample Event Fixtures (`tests/fixtures/sample_events.json`, seed `42`):**
  - 170 normal `outgoing_transfer` chains (business hours, dual approval > `50000.000` JOD).
  - 20 normal `salary_batch` chains from `payroll_svc` (dual approval > `200000.000` JOD).
  - 10 labelled anomalies: 5 `collusion` (unseen maker/checker pair at `02:30` Asia/Amman) + 5 `smurfing` (distinct accounts within a 3-minute burst).
- **Secrets Verification:** `git check-ignore -v` confirmed both `infra/secrets/certs/ca.key` and `infra/secrets/keys/payments_svc.pem` are ignored by `.gitignore`.

---

## 6. Verification Results

| Check / Command | Result | Details |
| --- | --- | --- |
| `Test-Path guard/policies.yaml` | `PASS` | `True` |
| `python -m ruff check .` | `PASS` | `All checks passed!` |
| `python -m ruff format --check .` | `PASS` | `60 files already formatted` |
| `python -P -m pytest -m "not integration" -v` (sandbox) | `28/29 PASS` | Only `test_certs.py` failed inside sandbox due to MSYS2 restriction (`NtCreateDirectoryObject ... 0xC0000022`) |
| `bash infra/certs/gen_certs.sh` (Git Bash, outside sandbox) | `PASS` | CA + 9 service certs + `stolen/` generated in `D:/Mizan/infra/secrets/certs` |
| `python -P -m pytest tests/unit/test_certs.py -v` (outside sandbox) | `PASS` | `1 passed in 3.97s` |
| `python infra/keys/gen_keys.py` | `PASS` | `Generated/verified 6 service keys -> D:\Mizan\infra\keys\registry.json` |
| `python simulator/seed_data.py --seed 42 --out data/seed` | `PASS` | `Wrote 4 seed files to data\seed (seed=42)` |
| `python tests/fixtures/make_samples.py` | `PASS` | `Wrote 190 normal payments and 10 anomalies to D:\Mizan\tests\fixtures\sample_events.json` |
| `python -P -m pytest -m integration tests/integration/test_schema.py` | `NOT RUN` | Docker Desktop daemon not running (`npipe:////./pipe/dockerDesktopLinuxEngine` not found) |

---

## 7. Issues Found and Fixed During Implementation

1. **Git Bash path conversion in `infra/certs/gen_certs.sh`:** Exporting `MSYS_NO_PATHCONV=1` globally broke `openssl.exe` when given `/d/Mizan/...`. Fixed by converting `CERTS_DIR` with `cygpath -m` (when available) and scoping `MSYS_NO_PATHCONV=1` only to `openssl req -subj`.
2. **Direct script execution imports:** `simulator/seed_data.py` and `tests/fixtures/make_samples.py` now ensure `REPO_ROOT` is on `sys.path` so they run directly (`python simulator/seed_data.py ...`, `python tests/fixtures/make_samples.py`) without requiring `PYTHONPATH=.`.
3. **Contract mismatch in `P0-H`:** Resolved by updating `AnomalyResult.model` to accept `"stub"` and `"error"` (with approval).

---

## 8. Remaining Steps to Close Gate `G0`

1. Start Docker Desktop and run:
   ```powershell
   docker compose up -d postgres
   .\.venv\Scripts\python.exe -P -m pytest -m integration tests/integration/test_schema.py -v
   ```
   *(If an older Postgres volume exists without `01-init.sql`/`02-roles.sql`, recreate it only when ready to wipe local DB data.)*
2. Update Gate `G0` status in `docs/GATES.md` from `IN_PROGRESS` to `PASS`.
3. Decide whether `data/seed/` should be committed or added to `.gitignore`.
4. Commit `phase0/foundation` and open/merge the PR to `main` to unblock Phase 1 (`P1-A`–`P1-H`).
