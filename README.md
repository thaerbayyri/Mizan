# Mizan · Flow Guard

An independent, fail-closed security guard service that stands in front of a bank's signing or settlement gateway and allows a financial operation to execute only if it passed through every legitimate step in the right order, came from a trusted service running a pinned container image, stayed within velocity limits, and cleared sensitive-operation and anomaly checks.

The idea is inspired by the October 29, 2026 Binance heist, where the attacker did not steal the signing keys but instead caused the signing system to sign requests that bypassed the approval workflow — the same pattern as the 2016 Bangladesh Bank heist.

> This project is a prototype running locally via `docker compose`, using synthetic data only (`seed=42`), with no internet required during the demo.

---

## System Architecture & Decision Flowchart

![Mizan Flow Guard End-to-End Architecture and POST /authorize Flowchart](docs/figures/flow-guard-flowchart.svg)

> **Editable Excalidraw diagram:** [`docs/figures/flow-guard-flowchart.excalidraw`](docs/figures/flow-guard-flowchart.excalidraw) — open or drag-and-drop this file into [Excalidraw](https://excalidraw.com/) to inspect, customize, or re-export it. Detailed Mermaid topology and sequence diagrams also live in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

### How a Request Flows Through Mizan

1. **Bank Network (`bank_net`):** `payments_svc` or `payroll_svc` (Maker) emits Ed25519-signed `CREATED` and `VALIDATED` events to Redis Streams; `approvals_svc` (Checker ≠ Maker, plus dual approval above threshold) emits `APPROVED`; `limits_svc` verifies daily caps and balance and emits `LIMIT_CHECKED`; `recorder.py` persists every event idempotently to PostgreSQL. A compromised `rogue` container simulates an attacker holding stolen mTLS credentials without valid approvals or a pinned image.
2. **Trust Boundary 1 (`guard_nginx :8443`):** Enforces mandatory mTLS against the internal CA, rejects missing/invalid client certificates with HTTP `400`, and forwards `X-Client-CN` plus the internal proxy secret to `guard` on the isolated `guard_internal` network.
3. **Decision Pipeline (`guard/decision.py`):** Evaluates six controls in strict order — **Provenance** (via read-only `docker-proxy` + `trusted_images.lock.json`) → **State Machine** → **Idempotency pre-check** → **Circuit Breaker** → **Sensitive Ops** → **AI Anomaly (Markov + IsolationForest, HOLD-only)**.
4. **Mandatory Pre-Response Audit Log & Outcomes:** Every decision is appended to the SHA-256 hash-chained `audit_log` in PostgreSQL **before** returning or forwarding. Any internal or storage error fails closed (`BLOCK` / `GUARD_ERROR`).
   - **ALLOW:** Atomically claims the payment ID in Redis, mints a short-lived (`<= 30s`), single-use Ed25519 `X-Guard-Token`, and forwards via `signer_nginx` to `signer_gateway` for signing and ledger settlement.
   - **HOLD:** Enqueues the request into `review_queue` for human separation-of-duties review on the Bank Managers Center (`:8501`).
   - **BLOCK:** Rejects immediately with bilingual (Arabic + English) reason codes; `signer_gateway` is never contacted.
   - **FREEZE:** Escalates the circuit breaker (`NORMAL → HOLD_NEW → CHANNEL_FROZEN → GLOBAL_FROZEN`); resetting requires two distinct operators within 10 minutes.

---

## Quickstart

> **Full guide for installation, Docker, and troubleshooting: [`docs/SETUP.md`](docs/SETUP.md).** Read it before your first run.

```bash
cp .env.example .env     # local-only settings
make setup               # certs, keys, build, pin images, init DB
make up                  # build images and start the full stack
make train               # generate 14-day synthetic data + train Markov & IForest
make test                # pytest -m "not integration" (unit + 12 scenarios)
make lint                # ruff check + format check
```

### Docker & Operations Commands

```bash
make up            # start the full stack (bank, guard, proxies, redis, postgres, dashboards)
make ps            # status of every container
make attack-up     # start the rogue attacker container (profile attack)
make bench         # run Locust benchmark against /authorize (writes results/bench.json)
make report        # compile results/metrics.md from all JSON/XML artifacts
make verify-audit  # verify the PostgreSQL SHA-256 audit hash chain
make demo          # interactive 3-minute live demo runner
make down          # stop everything (volumes are kept)
```

| Service | URL from the host |
| --- | --- |
| `payments_svc` | `http://localhost:8001/health` |
| `guard` (via `guard_nginx` mTLS) | `https://localhost:8443/health` |
| Bank Managers Center (`dashboard/app.py`) | `http://localhost:8501` |
| Adversary Console (`dashboard/attacker_app.py`) | `http://localhost:8502` |
| `redis` / `postgres` | `localhost:6379` / `localhost:5432` |

The guard is attached only to `guard_internal` and is reachable exclusively through `guard_nginx`. Requires Python 3.11 and Docker. Install dev dependencies with `pip install -e ".[dev]"`.

---

## 1. Project Overview & Verified Metrics

### The Four Questions the Guard Asks

1. Did the operation pass through every step in the right order?
2. Did the request come from a known service running an approved code image?
3. Are the velocity and volume within normal bounds?
4. Does this sequence look familiar compared to historical behavior?

A single "no" is enough to block, freeze, or hold for human review. Possible decisions: **ALLOW**, **HOLD**, **BLOCK**, and **FREEZE**.

### The Six Controls

| # | Control | Description |
| --- | --- | --- |
| 1 | State Machine | `CREATED → VALIDATED → APPROVED → LIMIT_CHECKED → SIGN_REQUESTED → SIGNED → SETTLED`, Ed25519 event signatures, Maker/Checker separation, dual approval above threshold, step timeouts, and duplicate-sign prevention |
| 2 | Provenance Verification | Service identity via mTLS (`X-Client-CN`) + pinned container image digest via read-only `docker-proxy` + allowed ops/channels per service |
| 3 | Circuit Breaker | Sliding 60 s / 600 s windows for count and sum per account, channel, and global using static or dynamic hourly `baselines.json`, with progressive freezing and two-person reset |
| 4 | Sensitive Operations | Permission grants, limit changes, new high-value beneficiary, off-hours high-value transfers: always routed to human review (`HOLD`) |
| 5 | AI Anomaly Detection | First-order Markov chain for event sequences + Isolation Forest for minute-level volume/rhythm. Adds risk (`HOLD`-only); never issues `BLOCK` alone |
| 6 | Audit Log | Append-only SHA-256 hash-chained PostgreSQL table written before every response; any modification or deletion breaks the chain |

### Tech Stack

Python 3.11 + FastAPI · Pydantic v2 · Redis 7 Streams & ZSETs · PostgreSQL 16 · Nginx mTLS + Ed25519 (`cryptography`) · scikit-learn + numpy · Streamlit · pytest (+ fakeredis) + Locust · ruff · Docker Compose.

### Measured Results (from [`results/metrics.md`](results/metrics.md))

All 12 automated security scenarios pass (`tests/scenarios/test_01_*` … `test_12_*`), meeting all four target criteria:

| Metric | Target | Measured | Source |
| --- | --- | --- | --- |
| Loss ratio vs. legacy baseline | `< 1%` | **0.00%** (baseline: `46/50` accepted, `3,031,756.186` JOD; guarded: `3,530,494.679` JOD protected, `0.000` JOD loss) | `results/baseline.json` + `results/guarded.json` |
| Detection time (first attack → first `BLOCK`/`FREEZE`) | `< 5 s` | **0.7565 s** | `results/guarded.json` |
| False hold rate (`day_14` normal) | `< 0.5%` | **0.25%** (collusion detection: **100.0%**, model `p50/p95`: `0.18 ms` / `0.29 ms`) | `results/ai_eval.json` |
| `/authorize` `p95` latency (Locust) | `< 50 ms` | **37.00 ms** (`332.05 req/s`) | `results/bench.json` |

---

## 2. Complete Modules & Functions Reference

Every module, class, and function in the repository is documented below, grouped by subsystem.

### 2.1 Mock Bank Services (`bank/`)

| Module | Classes / Functions | What It Does |
| --- | --- | --- |
| [`bank/payments_svc.py`](bank/payments_svc.py) | `CreatePaymentRequest`, `_require_bank_auth`, `_get_mtls_client`, `_parse_positive_amount`, `create_payment`, `submit_payment` | **Maker service:** authenticates bank API callers, validates positive JOD amounts (3-decimal fils), emits signed `CREATED` and `VALIDATED` events (`create_payment`), and submits completed chains over mTLS to `guard_nginx` (`submit_payment`). |
| [`bank/approvals_svc.py`](bank/approvals_svc.py) | `ApproveRequest`, `_require_bank_auth`, `approve_payment` | **Checker service:** validates caller auth and emits Ed25519-signed `APPROVED` events for an existing payment chain (supports dual approval by distinct checkers). |
| [`bank/limits_svc.py`](bank/limits_svc.py) | `_require_bank_auth`, `check_limits` | **Limits service:** queries PostgreSQL for account daily limits and available balance, verifies the payment stays within bounds, and emits a signed `LIMIT_CHECKED` event. |
| [`bank/payroll_svc.py`](bank/payroll_svc.py) | `SalaryBatchRequest`, `_require_bank_auth`, `_get_mtls_client`, `_validate_total`, `create_salary_batch`, `submit_salary_batch` | **Payroll service:** runs the `salary_batch` workflow reusing `bank/common`, validating batch totals, emitting `CREATED`/`VALIDATED`, and submitting payroll batches over mTLS to the guard. |
| [`bank/signer_gateway.py`](bank/signer_gateway.py) | `SignRequest`, `_get_guard_public_key`, `authorize_caller`, `_parse_amount`, `sign_payment`, `get_stats` | **Signing gateway:** operates in `guarded` mode by default (requiring a valid, short-lived, single-use Ed25519 `X-Guard-Token` bound to the payment fields; rejects with `403` if missing/invalid or guard is down) or opt-in `legacy` mode for the unguarded baseline demo. Records settled payments in PostgreSQL and exposes cumulative stats via `get_stats`. |
| [`bank/recorder.py`](bank/recorder.py) | `ensure_group`, `insert_event`, `process_batch`, `run_forever` | **Event persistence worker:** creates a Redis Streams consumer group on `events:all`, reads event batches, inserts them idempotently into the PostgreSQL `events` table, and commits **before** calling `XACK`. |

### 2.2 Shared Bank Utilities (`bank/common/`)

| Module | Classes / Functions | What It Does |
| --- | --- | --- |
| [`bank/common/contracts.py`](bank/common/contracts.py) | `_check_amount`, `Event`, `AuthorizeRequest`, `AuthorizeResponse`, `AnomalyResult` | Frozen Pydantic v2 data models mirroring [`docs/CONTRACTS.md`](docs/CONTRACTS.md), enforcing 3-decimal JOD money strings and strict ISO-8601 UTC millisecond timestamps. |
| [`bank/common/canonical.py`](bank/common/canonical.py) | `_normalize`, `canonical_json` | Recursively normalizes dicts, lists, Decimals, and datetimes into deterministic UTF-8 canonical JSON bytes (`sort_keys=True`, compact separators) for Ed25519 signing and SHA-256 audit hashing. |
| [`bank/common/signing.py`](bank/common/signing.py) | `load_private_key`, `_decode_public_key`, `load_registry`, `_event_payload_bytes`, `sign_event`, `verify_event`, `_b64url_encode`, `_b64url_decode`, `sign_token`, `verify_token` | Ed25519 cryptography layer: loads PKCS8 PEM keys and `infra/keys/registry.json`, signs and verifies `Event` payloads (excluding `sig`), and signs/verifies compact base64url guard-to-signer `X-Guard-Token` payloads with expiry checks. |
| [`bank/common/bus.py`](bank/common/bus.py) | `payment_stream_key`, `create_redis`, `publish`, `_decode_entry`, `read_chain`, `ping_redis` | Redis Streams event bus wrapper: publishes signed events to both `events:{payment_id}` and `events:all`, reads ordered payment event chains via `XRANGE`, and checks Redis liveness. |
| [`bank/common/db.py`](bank/common/db.py) | `create_db_pool`, `db_conn`, `ping_db` | PostgreSQL (`psycopg3`) bounded connection pool factory, context manager yielding dict-row connections, and `SELECT 1` health probe. |
| [`bank/common/clock.py`](bank/common/clock.py) | `now_utc`, `now_iso_ms`, `epoch_ms` | Injectable UTC clock helpers returning timezone-aware datetimes, ISO-8601 millisecond strings with trailing `Z`, and integer epoch milliseconds for deterministic testing. |
| [`bank/common/config.py`](bank/common/config.py) | `_default_database_url`, `ServiceSettings`, `load_settings` | Environment-driven configuration dataclass loading Redis/Postgres URLs, mTLS certificate paths, signing key paths, and service IDs. |
| [`bank/common/service_base.py`](bank/common/service_base.py) | `JsonLogFormatter`, `configure_json_logging`, `build_and_emit`, `create_mtls_client`, `create_service_app` | Shared FastAPI factory for mock bank services: configures structured JSON logging (`payment_id`, `trace_id`), builds/signs/publishes events, creates mTLS `httpx` clients, and wires standard `/health` endpoints. |
| [`bank/common/events.py`](bank/common/events.py) & [`bank/common/clients.py`](bank/common/clients.py) | Module stubs | Reserved namespace stubs whose concrete implementations live in `contracts.py`, `canonical.py`, `bus.py`, and `db.py`. |

### 2.3 Guard Core (`guard/`)

| Module | Classes / Functions | What It Does |
| --- | --- | --- |
| [`guard/api.py`](guard/api.py) | `_verify_proxy_secret`, `_verify_admin_auth`, `_load_events_from_postgres`, `_load_events_for_payment`, `_load_history_snapshot`, `_forward_to_signer`, `_audit_append_db`, `_enqueue_review`, `lifespan`, `health`, `authorize_endpoint`, `get_decisions` | **Guard FastAPI entrypoint:** manages startup/shutdown of DB pool, Redis, attestor, breaker, and AI models (`lifespan`); verifies `guard_nginx` proxy secret and admin headers; loads live payment chains from Redis Streams (falling back to PostgreSQL); caches beneficiary/op `HistorySnapshot`; exposes `GET /health`, `POST /authorize`, and `GET /decisions`; enqueues `HOLD` items and forwards `ALLOW` tokens to `signer_gateway`. |
| [`guard/decision.py`](guard/decision.py) | `DecisionContext`, `DecisionDeps`, `_build_response`, `_safe_audit`, `authorize` | **Decision orchestrator:** executes the 6 controls in deterministic order (Provenance → State Machine → Idempotency → Circuit Breaker → Sensitive Ops → AI Anomaly), guarantees hash-chained audit logging **before** returning or forwarding, releases unclaimed idempotency keys on pre-audit errors, and fails closed (`BLOCK` + `GUARD_ERROR`) on any unexpected exception. |
| [`guard/provenance.py`](guard/provenance.py) | `Attestor`, `load_image_lock`, `_image_check_disabled`, `trusted` | **Provenance verifier:** validates the mTLS `X-Client-CN` against `policies.yaml`, resolves caller IP to its running container image ID via `DockerAttestor` and checks `guard/trusted_images.lock.json`, and verifies that both `op_type` and `channel` are permitted for that service. |
| [`guard/attestor.py`](guard/attestor.py) | `_normalize_docker_url`, `DockerAttestor` (`__init__`, `close`, `_fetch_containers`, `_refresh_cache`, `image_for_ip`) | **Container image attestor:** queries the read-only `docker-socket-proxy` (`CONTAINERS=1` only), caches container IP → image ID mappings with a short TTL, and fails closed (`None`) on lookup errors or unknown IPs. |
| [`guard/state_machine.py`](guard/state_machine.py) | `Result`, `_add_reason`, `_parse_ts`, `_check_chain_consistency`, `_check_signatures_and_emitters`, `_check_order_and_completeness`, `_check_maker_checker_and_dual`, `_check_timeouts`, `evaluate` | **Pure approval-chain verifier:** verifies every event's Ed25519 signature and authorized emitter, ensures field consistency across the chain (`amount`, `channel`, `beneficiary`, `account`, `op_type`), checks strict step order (`CREATED → VALIDATED → APPROVED → LIMIT_CHECKED`), enforces `maker != checker` and dual approval above channel thresholds, and validates step-to-step and limit-to-sign timeouts. |
| [`guard/idempotency.py`](guard/idempotency.py) | `claim`, `is_claimed`, `release` | **Duplicate-sign prevention:** uses Redis `SET NX EX 86400` to pre-check (`is_claimed`), atomically claim (`claim`) a `payment_id` only when `ALLOW` is reached, and `release` on pre-dispatch internal failure. |
| [`guard/circuit_breaker.py`](guard/circuit_breaker.py) | `BreakerLevel`, `Thresholds`, `ThresholdsProvider`, `StaticThresholdsProvider`, `DynamicThresholdsProvider`, `WindowMetrics`, `Trip`, `evaluate_windows`, `_default_clock_ms`, `CircuitBreaker` (`state`, `_effective_cutoff`, `check_and_record`, `_sum_since`, `reset`) | **Sliding-window velocity containment:** tracks 60 s and 600 s counts and JOD sums in Redis ZSETs per account, per channel, and globally. Supports fixed policy caps (`StaticThresholdsProvider`) or hourly adaptive caps from `baselines.json` (`DynamicThresholdsProvider`). Escalates `NORMAL → HOLD_NEW → CHANNEL_FROZEN → GLOBAL_FROZEN` and requires two distinct operators within 10 minutes to reset a scope. |
| [`guard/sensitive_ops.py`](guard/sensitive_ops.py) | `HistorySnapshot`, `_is_business_hours`, `check`, `check_for_decision` | **Sensitive operations gate:** detects privileged ops (`grant_permission`, `change_limit`, `add_beneficiary_high_value`), new high-value beneficiaries, unseen op types, and off-hours high-value transfers, always routing them to human review (`HOLD`). |
| [`guard/review.py`](guard/review.py) | `ReviewError`, `ReviewItem` (`required_approvals`), `apply_review_action` | **Human review rules:** pure domain logic enforcing separation of duties (reviewer cannot be the payment's maker or checker, and cannot approve twice) and dual-reviewer requirements before releasing a held payment. |
| [`guard/api_review.py`](guard/api_review.py) | `_verify_admin`, `ReviewActionBody`, `BreakerResetBody`, `list_pending_reviews`, `_forward_approved_hold`, `act_on_review`, `get_breaker_state`, `reset_breaker` | **Operator API endpoints:** exposes `GET /review/pending`, `POST /review/{review_id}` (applying `review.py` rules, emitting `SIGN_REQUESTED`, minting `X-Guard-Token`, and forwarding approved holds to `signer_gateway`), `GET /breaker/state`, and `POST /breaker/reset` (two-person breaker reset). |
| [`guard/audit_log.py`](guard/audit_log.py) | `_normalize_ts`, `compute_hash`, `verify_rows`, `head`, `append` | **Tamper-evident audit log:** acquires a PostgreSQL transaction advisory lock, fetches the previous hash (`head`), computes `sha256(prev_hash + canonical_json(row))`, and inserts an append-only row. `verify_rows` validates full chain integrity without DB access. |
| [`guard/policies.py`](guard/policies.py) | `PolicyError`, `WorkflowPolicy`, `ServicePolicy`, `CircuitBreakerPolicy`, `BusinessHoursPolicy` (`weekday_numbers`), `SensitiveRulesPolicy`, `AnomalyPolicy`, `Policy`, `load_policy` | **Policy loader & validator:** parses and strictly validates [`guard/policies.yaml`](guard/policies.yaml) into typed Pydantic v2 models (states, emitters, dual-approval thresholds, business hours, breaker windows, anomaly toggles). |
| [`guard/reasons.py`](guard/reasons.py) | `to` | **Bilingual reason mapper:** maps machine reason codes (e.g., `UNTRUSTED_SOURCE`, `MAKER_IS_CHECKER`, `VELOCITY_EXCEEDED`, `UNUSUAL_SEQUENCE`) into parallel `(reasons_ar, reasons_en)` human-readable lists. |
| [`guard/token.py`](guard/token.py) | `mint_allow_token` | **Authorization token minter:** creates a short-lived (`<= 30s`), single-use Ed25519-signed `X-Guard-Token` cryptographically bound to `payment_id`, `account_id`, `beneficiary_id`, `op_type`, `amount_jod`, and `channel`. |

### 2.4 AI Anomaly Detection (`guard/anomaly/`)

| Module | Classes / Functions | What It Does |
| --- | --- | --- |
| [`guard/anomaly/combined.py`](guard/anomaly/combined.py) | `load_models`, `get_feature_context`, `_history_to_feature_vector`, `score` | **Hot-path combined scorer (no pandas):** loads trained Markov, TokenContext, IForest, and calibrated `thresholds.json`, extracts the live 11-feature vector directly from events, and combines Markov + IForest scores in `< 1 ms` (`HOLD`-only, never `BLOCK`). |
| [`guard/anomaly/markov.py`](guard/anomaly/markov.py) | `_translate_transition`, `MarkovModel` (`fit`, `_service_from_tokens`, `_transition_nll`, `score_raw`, `score`, `save`, `load`) | **Sequence anomaly model:** per-service first-order Markov chain with Laplace smoothing over tokenized payment chains; computes mean negative log-likelihood, maps to a `[0, 1]` percentile rank, and returns the top-2 human-readable anomalous transitions. |
| [`guard/anomaly/tokens.py`](guard/anomaly/tokens.py) | `TokenContext`, `hour_bucket`, `amount_bucket`, `tokenize` | **Event-chain tokenizer:** buckets timestamps into `Asia/Amman` time-of-day (`work`, `evening`, `night`) and JOD amounts (`S`, `M`, `L`), converting raw event chains into symbolic transition sequences for `MarkovModel`. |
| [`guard/anomaly/iforest.py`](guard/anomaly/iforest.py) | `_avg_path_length`, `_extract_fast_trees`, `IForestModel` (`_ensure_fast_trees`, `_raw_score_fast`, `fit`, `score`, `save`, `load`) | **Volume/rhythm anomaly model:** wraps scikit-learn `IsolationForest` and extracts compact pure-Python/NumPy traversal tables (`_extract_fast_trees`) to achieve sub-millisecond `[0, 1]` inference on the hot path. |
| [`guard/anomaly/features.py`](guard/anomaly/features.py) | `FeatureContext`, `_parse_ts`, `_compute_vector`, `minute_features_from_events`, `record_event`, `live_features` | **Shared offline/live feature extractor:** computes the 11-element per-minute behavioral vector (counts, sums, channel mix, maker/beneficiary diversity, time-of-day) from either offline DataFrames or live 60-second Redis ZSET windows (`feat:<service_id>`). |
| [`guard/anomaly/baselines.py`](guard/anomaly/baselines.py) | `validate_baselines_schema`, `_hourly_stats`, `compute_baselines`, `main` | **Dynamic breaker baseline builder:** aggregates 14-day synthetic traffic (including zero-activity minutes) into per-channel and global hourly statistics, validates against the frozen contract, and writes `guard/anomaly/models/baselines.json`. |
| [`guard/anomaly/train_markov.py`](guard/anomaly/train_markov.py) | `_parse_day_range`, `_load_days`, `_extract_chains`, `_build_context`, `_make_collusion_chains`, `_write_eval_report`, `main` | Trains `MarkovModel` on simulated days 1–12, evaluates on calibration day 13 + synthetic collusion chains, saves the artifact, and writes `results/markov_eval.md`. |
| [`guard/anomaly/train_iforest.py`](guard/anomaly/train_iforest.py) | `_parse_day_range`, `_load_seed_feature_context`, `build_minute_features_df`, `main` | Aggregates `CREATED` events from simulated days 1–12 into minute-level feature DataFrames, fits `IForestModel`, and saves the model artifact with SHA-256 manifest entry. |
| [`guard/anomaly/train.py`](guard/anomaly/train.py) | `_build_minute_vectors`, `calibrate`, `main` | Calibrates combined Markov + IsolationForest thresholds on held-out `day_13` to achieve `< 0.5%` normal false-hold rate and writes `guard/anomaly/models/thresholds.json`. |
| [`guard/anomaly/evaluate.py`](guard/anomaly/evaluate.py) | `evaluate_all`, `main` | Evaluates the combined model on untouched `day_14` plus Scenario 6 (smurfing) and Scenario 9 (staff collusion), writing `results/ai_eval.json` and `results/ai_eval.md`. |
| [`guard/anomaly/manifest.py`](guard/anomaly/manifest.py) | `sha256_file`, `update_manifest`, `verify_artifact` | **Model integrity guard:** records and verifies SHA-256 digests of `.joblib` model files in `guard/anomaly/models/manifest.sha256.json` before deserialization. |
| [`guard/anomaly/tz.py`](guard/anomaly/tz.py) | `to_amman`, `is_business_hours` | Stdlib `Asia/Amman` timezone conversion and Sun–Thu 08:00–16:00 business-hours check (decoupled from `simulator/`). |
| [`guard/anomaly/stub.py`](guard/anomaly/stub.py) | `score` | Neutral fallback scorer returning `is_anomalous=False` for tests or runs before models are trained. |

### 2.5 Traffic & Attack Simulators (`simulator/`)

| Module | Classes / Functions | What It Does |
| --- | --- | --- |
| [`simulator/seed_data.py`](simulator/seed_data.py) | `generate_accounts`, `generate_beneficiaries`, `generate_employees_and_pairs`, `write_seed_files`, `load_into_db`, `main` | Deterministically generates 2,000 accounts (70% individual / 30% corporate), 5,020 beneficiaries (20 attacker-flagged), 60 employees + 2 operators, and usual maker→checker pairs; writes `data/seed/*.json` and loads them into PostgreSQL. |
| [`simulator/distributions.py`](simulator/distributions.py) | Traffic & channel constants | Defines business-day volumes (`5k–10k`), weekend factor (`2%`), 24-hour `Asia/Amman` NHPP weights, channel mix (`70% CliQ / 20% RTGS / 10% SWIFT`), log-normal JOD amount parameters, month-end payroll burst settings, and step timing ranges. |
| [`simulator/common.py`](simulator/common.py) | `make_rng`, `generate_jordanian_iban`, `to_amman`, `is_business_hours`, `format_utc_ts`, `format_jod` | Shared seeded RNG factory, valid Jordanian IBAN generator (`JO` + 28 chars), timezone helpers, UTC millisecond formatting, and 3-decimal JOD formatting. |
| [`simulator/offline_generator.py`](simulator/offline_generator.py) | `_load_seed_data`, `_last_business_day_in_window`, `_det_uuids`, `_sample_day_timestamps_ms`, `_sample_amounts`, `_build_day_table`, `generate_dataset`, `main` | Vectorized NumPy/PyArrow generator producing 14 days (`day_01.parquet` … `day_14.parquet`, ~100k transactions) with realistic NHPP hourly curves, channel distributions, dual approvals, and a month-end payroll burst. |
| [`simulator/normal_day.py`](simulator/normal_day.py) | `_load_seed_choices`, `_send_one_payment`, `run_live`, `main` | Live traffic generator sending complete normal payment workflows (`create → approve → check_limits → submit`) against the running Docker Compose bank stack. |
| [`simulator/attacks/binance_replay.py`](simulator/attacks/binance_replay.py) | `_det_uuid`, `_load_seed_ids`, `_sample_amount`, `generate_payloads`, `_resolve_target`, `_send_one`, `run_replay`, `main` | Deterministically generates 50 identical unauthorized high-value signing payloads and replays them against either the legacy unguarded signer (baseline) or the guarded stack. |
| [`simulator/attacks/rogue/attacker.py`](simulator/attacks/rogue/attacker.py) | `send_attack_request`, `RogueHandler` (`do_GET`, `do_POST`), `main` | HTTP server running inside the untrusted `rogue` container with stolen `payments_svc` certs; executes unauthorized signing attempts on demand from CLI scripts or the Adversary Console (`:8502`). |
| [`simulator/attacks/scenarios.py`](simulator/attacks/scenarios.py) | `_det_uuid`, `_fmt_ts`, `generate_smurfing_burst`, `generate_collusion_chains` | Deterministic generators for **Scenario 6** (structured smurfing burst inside a single 60 s window) and **Scenario 9** (valid-order insider collusion chains at 02:30 `Asia/Amman`). |

### 2.6 Dashboards (`dashboard/`)

| Module | Classes / Functions | What It Does |
| --- | --- | --- |
| [`dashboard/app.py`](dashboard/app.py) | Streamlit app (`:8501`) | **Bank Managers Center:** displays live signer loss vs. baseline SVG chart, protected JOD volume, detection latency, decision distribution bars, circuit breaker status with two-person reset controls, human review queue approval/rejection actions, and SHA-256 audit chain verification. |
| [`dashboard/attacker_app.py`](dashboard/attacker_app.py) | Streamlit app (`:8502`) | **Adversary / Attacker Console:** shows live `rogue` container health, allows launching targeted or burst attacks against either Flow Guard (`guard_nginx:8443`) or the legacy signer (`signer_gateway:8000`), and tracks stolen JOD vs. hard prevention rate. |
| [`dashboard/components/helpers.py`](dashboard/components/helpers.py) | `format_jod`, `parse_amount_jod`, `sanitize_url`, `format_amman_ts`, `load_json_artifact`, `load_guarded_summary`, `load_baseline_summary`, `load_bench_summary`, `fetch_signer_stats`, `fetch_decisions`, `fetch_breaker_state`, `reset_breaker`, `fetch_review_queue`, `submit_review_action`, `fetch_audit_summary`, `verify_audit_chain`, `fetch_recent_ledger` | Safe formatting/URL sanitization helpers, JSON results loaders, mTLS/admin HTTP clients for Guard and Signer APIs, and read-only PostgreSQL audit/ledger queries. |
| [`dashboard/components/rogue_client.py`](dashboard/components/rogue_client.py) | `_rogue_base_url`, `fetch_rogue_health`, `launch_rogue_attack` | HTTP bridge between the Adversary Console UI (`:8502`) and the `rogue` attacker container. |
| [`dashboard/components/styles.py`](dashboard/components/styles.py) | `_esc`, `status_badge`, `kpi_strip_html`, `loss_comparison_svg`, `decision_bars_html`, `attack_feed_html` | Escaped HTML/CSS design system and inline SVG visualization components for both dashboards (prevents HTML/XSS injection). |

### 2.7 Automation Scripts & Infrastructure (`scripts/`, `infra/`)

| Module | Functions | What It Does |
| --- | --- | --- |
| [`scripts/pin_images.py`](scripts/pin_images.py) | `_docker_image_id`, `build_lock`, `print_diff`, `main` | Inspects built/running Docker image IDs for approved bank services and writes the pinned allowlist to `guard/trusted_images.lock.json`. |
| [`scripts/verify_audit.py`](scripts/verify_audit.py) | `_load_dotenv_values`, `_default_db_url`, `verify_database`, `main` | CLI verifier that reads the entire PostgreSQL `audit_log` and runs `guard.audit_log.verify_rows` to detect any altered or deleted row. |
| [`scripts/run_baseline.py`](scripts/run_baseline.py) | `main` | Runs the 50-request Binance replay attack against the legacy unguarded signer and writes `results/baseline.json`. |
| [`scripts/run_guarded.py`](scripts/run_guarded.py) | `_query_db_loss_jod`, `_run_via_rogue_container`, `run_guarded_attack`, `main` | Runs the identical 50-request attack from inside the `rogue` container over mTLS against Flow Guard, verifies zero ledger loss, and writes `results/guarded.json`. |
| [`scripts/run_all_scenarios.py`](scripts/run_all_scenarios.py) | `main` | Executes all 12 automated security scenario tests (`tests/scenarios/`) and writes JUnit XML to `results/scenarios.xml`. |
| [`scripts/bench.py`](scripts/bench.py) | `_parse_stats_csv`, `_write_perf_note`, `run_bench`, `main` | Runs headless Locust load tests (`tests/load/locustfile.py`) against `/authorize`, writes `results/bench.json`, and updates [`docs/PERF.md`](docs/PERF.md). |
| [`scripts/report.py`](scripts/report.py) | `_load_json`, `_parse_scenarios_xml`, `build_report`, `main` | Aggregates `baseline.json`, `guarded.json`, `scenarios.xml`, `ai_eval.json`, and `bench.json` into [`results/metrics.md`](results/metrics.md). |
| [`scripts/plot_sim.py`](scripts/plot_sim.py) | `_draw_bar_chart`, `generate_plots`, `main` | Renders simulation sanity charts (`docs/figures/hourly_volume.png` and `docs/figures/amount_by_channel.png`) using Pillow. |
| [`scripts/demo.py`](scripts/demo.py) | `build_demo_steps`, `_run_action`, `run_demo`, `main` | Interactive 3-minute live demo orchestrator stepping through legacy baseline vs. guarded defense, dashboards, and audit verification. |
| [`infra/keys/gen_keys.py`](infra/keys/gen_keys.py) | `_chmod_600`, `_load_or_generate_key`, `_raw_public_key_b64`, `generate_keys`, `main` | Generates Ed25519 private keys in `infra/secrets/` (mode `0600`) for every bank and guard service and writes the public key mapping to `infra/keys/registry.json`. |
| [`infra/certs/gen_certs.sh`](infra/certs/gen_certs.sh) | Shell script | Generates the internal root CA and per-service mTLS leaf certificates for `payments_svc`, `payroll_svc`, `guard`, `guard_nginx`, and `signer_nginx`. |
| [`infra/docker/placeholder.py`](infra/docker/placeholder.py) | `health` | Minimal FastAPI `/health` placeholder used during Phase 0 container scaffolding before real service commands replaced it. |

---

## 3. Repository Layout

```text
Mizan/
├── README.md, AGENTS.md, CLAUDE.md          # Overview, flowchart, function reference, and agent rules
├── docker-compose.yml                       # Full guarded stack (bank_net + isolated guard_internal)
├── docker-compose.legacy.yml                # Unguarded legacy baseline profile
├── Makefile                                 # Setup, train, test, lint, bench, report, verify-audit, demo
├── bank/                                    # Mock bank services + bank/common/ (contracts, signing, bus, db)
├── guard/                                   # Guard API, decision pipeline, provenance, state machine, breaker, audit
│   ├── policies.yaml                        # Declarative workflow, service, breaker, and sensitive-op policy
│   ├── trusted_images.lock.json             # Pinned Docker image digests for allowed services
│   └── anomaly/                             # Markov + IsolationForest models, feature extraction, training, eval
├── simulator/                               # Seed data, 14-day offline generator, live traffic, attack scenarios
├── dashboard/                               # Bank Managers Center (:8501) & Adversary Console (:8502)
├── infra/                                   # Nginx mTLS configs, cert/key scripts, Redis ACLs, Postgres SQL schema
├── scripts/                                 # Baseline/guarded/scenario/bench/report/audit/demo CLI runners
├── tests/                                   # unit/, scenarios/ (12 scenarios), integration/, redteam/, load/
├── results/                                 # Measured JSON/MD/XML artifacts (metrics.md, ai_eval, bench, guarded)
├── docs/                                    # SPEC, CONTRACTS, ARCHITECTURE, SETUP, DEMO, PERF, RED_TEAM, figures/
└── plan/                                    # Project plan and per-phase / per-member task prompts
```

---

## 4. Team Roles & Implementation Phases

Seven tracks, each owning an independent slice of the codebase so everyone worked in parallel across Phases 0–5:

| Member | Role | Responsibility | Tasks |
| --- | --- | --- | --- |
| **SEC-4** · thaer (Thaer) | Team Lead, Red Team & Integration | Repo skeleton and contracts, bank services, attack scenarios, `/authorize` API and decision logic, merge review, red teaming, demo script and `make demo` | P0-A, P0-B, P1-A, P2-A, P2-E, P3-F, P4-A, P4-B, P5-A |
| **SEC-1** · omar | Provenance & Identity | Local certs, signing gateway (legacy & guarded), mTLS & provenance, docs | P0-C, P1-C, P2-C, P2-D, P4-F |
| **SEC-2** · omar | Approval Chain Integrity | Ed25519 signing and keys, payroll service, policies, state machine and idempotency, docs | P0-D, P1-B, P2-B, P4-F |
| **SEC-3** · obaida | Containment & Audit | Database schema, hash-chained audit log, circuit breaker (static then dynamic), sensitive ops, Locust benchmarking | P0-E, P1-D, P1-E, P2-F, P3-D, P4-C |
| **AI-1** · tema | Data, Simulation & Dashboard | Bank seed data, offline day generator, Streamlit dashboard, scenario 6 & 9 attack data, backup video recording | P0-F, P1-F, P2-J, P3-E, P4-D, P5-B |
| **AI-2** · jodi | Sequence Model (Markov) | Sample event fixture, event tokenization and Markov v1, training on full data, final delivery, clean-machine offline run | P0-G, P1-G, P2-G, P3-A, P4-G |
| **AI-3** · jodi | Isolation Forest & Evaluation | Model interface and stub, features and v1 model, baselines file, combined model and threshold tuning, evaluation of scenarios 6/9/10, numbers consistency | P0-H, P1-H, P2-H, P3-B, P3-C, P4-E |

Each person has a `plan/<name>-tasks/` folder containing `ROLE_PROMPT.md` and `TASKS.md`: [`thaer`](plan/thaer-tasks/TASKS.md) · [`omar`](plan/omar-tasks/TASKS.md) · [`obaida`](plan/obaida-tasks/TASKS.md) · [`jodi`](plan/jodi-tasks/TASKS.md) · [`tema`](plan/tema-tasks/TASKS.md). Full task index in [`plan/tasks/README.md`](plan/tasks/README.md).

---

## 5. How to Change Policy

1. Edit [`guard/policies.yaml`](guard/policies.yaml) (e.g., raise the dual-approval threshold for `swift` or add a new sensitive operation under `sensitive_ops`).
2. Validate the file with: `python -P -m pytest tests/unit/test_policies.py`.
3. Restart the guard service: `docker compose restart guard`.
4. **Two-person rule:** Any policy change or circuit-breaker reset must be reviewed and approved by two operators in production.

```yaml
# Example: add a new sensitive operation or raise the SWIFT threshold
dual_approval:
  swift: "100000.000"
sensitive_ops:
  - grant_permission
  - change_limit
  - add_beneficiary_high_value
```

---

## 6. Limitations

- This prototype uses **synthetic simulated data** (`seed=42`) and does not reflect real banking data.
- It does not prevent the initial breach — it turns a catastrophic unauthorized signing event into a contained incident. Collusion between maker and checker passes deterministic workflow checks, leaving the anomaly models and circuit breaker as the active defenses.
- The guard is a high-value target, so it runs on an isolated network (`guard_internal`) with separate identity/permissions and holds **no bank signing keys**.
- Redis Streams provides lower durability than production brokers like Kafka, and `guard/policies.yaml` should be mounted `:ro` in production (documented in [`docs/RED_TEAM.md`](docs/RED_TEAM.md)).
- Under high concurrency on Docker Desktop for Windows, single-worker `uvicorn` + synchronous `sklearn` can push `/authorize` latency up; production deployments should use multi-worker/process pools (documented in [`docs/PERF.md`](docs/PERF.md)).

---

## Sources

- [SOCRadar: How the Binance Hack (October 2026) Unfolded](https://socradar.io/blog/binance-hack-6-3b-hot-wallet-theft/)
- [BleepingComputer: Binance probes potential $5.8 billion crypto-theft hack](https://bleepingcomputer.com/news/security/binance-probes-potential-58-billion-crypto-theft-hack)
