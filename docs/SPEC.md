# Build "Flow Guard" — Full Project Prompt for Claude Code

You are building a complete, runnable prototype for a hackathon (Central Bank of Jordan Digital Challenge — AI & Cybersecurity). Read this entire prompt before writing any code. First write `docs/plans/README.md` summarising your implementation plan per milestone, then implement milestone by milestone. After each milestone: run the tests, fix failures, update `README.md`, and make a git commit (`M<n>: <summary>`). Do not skip acceptance criteria. If something in this spec is technically impractical, choose the simplest robust alternative, record it in `docs/DECISIONS.md`, and continue.

---

## 1. What we are building

**Flow Guard** is an independent service that sits in front of a bank's signing/settlement gateway. It only lets a financial operation be signed if:

1. It went through every legitimate workflow step **in the correct order** (state machine + maker/checker).
2. The request comes from a **known service running an approved code version** (mTLS identity + container image digest allowlist).
3. Velocity and volume are **within normal bounds** (circuit breaker).
4. The event sequence **looks familiar** compared with history (AI anomaly detection — raises risk, never blocks alone).

A single "no" is enough to block or hold — even if the cryptographic signature on the request itself is valid.

**Motivation (for README and demo):** In the Binance hot-wallet theft (29 Oct 2026, ~$6.3B), attackers did not steal keys; a malicious container deployed with a stolen deployment token reached the internal signing service and got it to sign requests that never went through approvals. Concurrent withdrawals across ~10 chains ran from 20:05 UTC until manual halt ~22:30 UTC. The same pattern hit Bangladesh Bank in 2016 via valid SWIFT messages sent from inside the bank. Jordanian banks don't hold crypto, but they have the same critical point: gateways that execute any correctly signed payment order (SWIFT, large core-banking transfers, CliQ settlement).

We prove value by **replaying the attack against a mock bank with and without the guard** and measuring loss, detection time, false positives and latency.

### Non-goals
- No real bank data, no real crypto, no internet access at runtime. Everything runs locally on one laptop via `docker compose`.
- The guard does not prevent initial compromise; it turns a breach into a contained incident.

---

## 2. Tech stack (fixed — do not substitute without recording why)

| Concern | Choice |
|---|---|
| Language / web | Python 3.11, FastAPI, uvicorn, pydantic v2, httpx |
| Event bus | Redis 7 Streams |
| Circuit-breaker counters | Redis sorted sets (sliding windows) |
| Event/audit/ledger storage | PostgreSQL 16 (psycopg 3) |
| Policies | `guard/policies.yaml` loaded with PyYAML into pydantic models |
| Service identity | mTLS with local CA (OpenSSL script) terminated by an nginx sidecar in front of the guard and the signer |
| Event signing | Ed25519 via `cryptography` |
| Code provenance | Docker image ID/digest of the calling container, resolved by the guard through a read-only Docker API proxy |
| AI | numpy Markov chain + scikit-learn IsolationForest, persisted with joblib |
| Synthetic traffic | Python simulator + Faker |
| Dashboard | Streamlit (Arabic, RTL) |
| Tests | pytest (+ fakeredis for unit tests), Locust for latency |
| Lint/format | ruff |
| Orchestration | Docker + docker compose, plus a `Makefile` |

---

## 3. Repository layout

```text
flow-guard/
├── bank/                         # mock bank (each file = one FastAPI service)
│   ├── common/                   # shared: event envelope, signing, redis/pg clients, config, clock
│   ├── payments_svc.py           # Maker: creates payments (CREATED), validates (VALIDATED)
│   ├── approvals_svc.py          # Checker: APPROVED (1 or 2 approvals)
│   ├── limits_svc.py             # LIMIT_CHECKED
│   ├── payroll_svc.py            # salary_batch only
│   ├── signer_gateway.py         # signs + settles; accepts ONLY guard-authorised requests in guarded mode
│   └── Dockerfile
├── guard/
│   ├── api.py                    # POST /authorize, /review, /breaker, /health
│   ├── state_machine.py
│   ├── provenance.py             # mTLS identity + image digest check
│   ├── attestor.py               # resolves caller IP -> container -> image id via Docker API proxy
│   ├── circuit_breaker.py
│   ├── sensitive_ops.py
│   ├── anomaly/
│   │   ├── markov.py
│   │   ├── iforest.py
│   │   ├── features.py
│   │   ├── train.py
│   │   └── models/               # *.joblib, thresholds.json, baselines.json (generated)
│   ├── audit_log.py
│   ├── decision.py               # authorize() orchestration
│   ├── reasons.py                # reason codes -> Arabic + English text
│   ├── policies.py               # pydantic models for policies.yaml
│   ├── policies.yaml
│   └── Dockerfile
├── simulator/
│   ├── normal_day.py             # live traffic against running services
│   ├── offline_generator.py      # generates N simulated days of event logs (no services) for training
│   └── attacks/
│       ├── binance_replay.py     # scenario 1 + 7 (rogue container, multi-channel)
│       ├── rogue/Dockerfile      # different image = different digest
│       └── scenarios.py          # scenarios 2–9, 12
├── infra/
│   ├── nginx/                    # mTLS termination configs for guard and signer
│   ├── certs/gen_certs.sh        # local CA + per-service certs (CN = service_id)
│   ├── keys/gen_keys.py          # Ed25519 key pair per service; public keys -> keys/registry.json
│   └── sql/init.sql              # schema
├── scripts/
│   ├── pin_images.py             # after build, writes trusted image ids into guard/trusted_images.lock.json
│   ├── verify_audit.py           # verifies hash chain, exits non-zero on break
│   ├── run_baseline.py           # attack with SIGNER_MODE=legacy -> results/baseline.json
│   ├── run_guarded.py            # same attack with guard -> results/guarded.json
│   └── report.py                 # builds results/metrics.md (tables for the slides)
├── dashboard/app.py
├── tests/
│   ├── unit/
│   ├── scenarios/                # the 12 scenarios, one test each
│   └── load/locustfile.py
├── docs/ (PLAN.md, DECISIONS.md, ARCHITECTURE.md, DEMO.md)
├── docker-compose.yml
├── Makefile
├── pyproject.toml
└── README.md (Arabic first section + English)
```

---

## 4. Domain model

### Channels
`swift`, `rtgs` (large core-banking transfers), `cliq`, `payroll`.

### Operation types
`outgoing_transfer`, `salary_batch`, plus sensitive ops: `grant_permission`, `change_limit`, `add_beneficiary_bulk`.

### Payment workflow states (strict order)
`CREATED → VALIDATED → APPROVED → LIMIT_CHECKED → SIGN_REQUESTED → SIGNED → SETTLED`

Rules:
- No skipping, no reordering, no going backwards.
- `APPROVED` actor ≠ `CREATED` actor (maker/checker). Above `dual_approval_above_jod` two APPROVED events from two distinct checkers, neither equal to the maker.
- Per-step timeouts from policy (e.g. `max_seconds_limit_to_sign: 300`).
- A payment can reach `SIGN_REQUESTED`/`SIGNED` only once (idempotency via Redis `SET authorized:{payment_id} NX`).
- Every event is signed by the emitting service's Ed25519 key; the guard verifies every signature against `infra/keys/registry.json` and checks that the event type is one that service is allowed to emit (e.g. only `approvals_svc` may emit `APPROVED`).

### Event envelope (`bank/common/events.py`)
```json
{
  "event_id": "uuid4",
  "payment_id": "uuid4",
  "type": "APPROVED",
  "service_id": "approvals_svc",
  "actor_id": "emp-0142",
  "op_type": "outgoing_transfer",
  "channel": "swift",
  "amount_jod": "12500.000",
  "beneficiary_id": "ben-…",
  "account_id": "acc-…",
  "ts": "2026-11-17T10:21:04.123Z",
  "payload": {},
  "sig": "base64(ed25519(canonical_json(envelope_without_sig)))"
}
```
Canonical JSON = `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)`. Amounts as decimal strings with 3 dp (JOD has fils).

Publishing: each event is `XADD`-ed to `events:{payment_id}` and to `events:all`; a recorder also persists it to the `events` table in Postgres. At `/authorize` time the guard reads the chain with `XRANGE events:{payment_id}` (synchronous, no race), verifies it, and replays it through the state machine.

---

## 5. Component specs

### 5.1 Mock bank services
- `payments_svc`: `POST /payments` (maker creates; emits CREATED then runs validation and emits VALIDATED — validation checks account exists, beneficiary format IBAN-like `JO\d{2}[A-Z]{4}\d{22}`, amount > 0).
- `approvals_svc`: `POST /payments/{id}/approve` with `actor_id`.
- `limits_svc`: `POST /payments/{id}/check-limits` — per-account daily limit, per-channel limit; emits LIMIT_CHECKED.
- After LIMIT_CHECKED, `payments_svc` sends `POST /authorize` to the guard (over mTLS) with `{payment_id, op_type, channel, amount_jod, service_id}`; on ALLOW the guard forwards to the signer (see 5.8). In **legacy mode** `payments_svc` calls the signer directly.
- `payroll_svc`: `salary_batch` only; month-end bursts.
- Seed data: ~2,000 accounts, ~5,000 beneficiaries, ~60 employees (makers/checkers), attacker-controlled beneficiaries flagged `is_attacker=true` (only used for loss accounting, never visible to the guard).

### 5.2 Signer gateway (`signer_gateway.py`)
- Env `SIGNER_MODE=legacy|guarded`.
- **legacy**: signs anything that arrives with a valid client cert of any internal service (models today's bank). This is the baseline.
- **guarded**: accepts only requests whose mTLS CN is `guard` AND that carry a guard-issued authorisation token: Ed25519-signed `{payment_id, amount_jod, channel, decision:"ALLOW", nonce, exp}` with `exp` ≤ 30 s; nonce stored to prevent replay. Anything else → 403. If the guard is down, nothing is ever authorised → fail-closed (scenario 11).
- On sign: emits SIGNED, writes to `ledger` (double entry: debit account, credit beneficiary), emits SETTLED.

### 5.3 Provenance (`provenance.py`, `attestor.py`)
- nginx in front of the guard enforces `ssl_verify_client on` against the local CA and forwards `X-Client-CN` and `X-Real-IP`; the guard listens only on an internal Docker network reachable only from nginx. Reject requests lacking these headers.
- `attestor.py` queries a read-only Docker API proxy (`tecnativa/docker-socket-proxy` with only `CONTAINERS=1`) to map caller IP → container → `Image` id. Cache 10 s.
- Trusted if: CN ∈ `services` in policy, image id ∈ `trusted_images.lock.json[service_id]`, and `op_type ∈ allowed_ops` for that service.
- `scripts/pin_images.py` generates the lock file after `docker compose build`. The rogue image is never pinned.
- For unit tests, attestor is injected/mocked. Env `PROVENANCE_IMAGE_CHECK=off` allowed only in unit tests.

### 5.4 State machine (`state_machine.py`)
Pure function: `evaluate(events, policy, now) -> Result(ok, reason_codes)`. Checks: signature validity, emitter allowed for event type, order, no duplicates, maker≠checker, dual approval, timeouts, consistency (amount/channel/beneficiary identical across all events of the chain and equal to the authorize request).

### 5.5 Circuit breaker (`circuit_breaker.py`)
- Sliding windows of 60 s and 600 s per `account`, per `channel`, and `global`: count and sum (Redis ZSET with score=ts, member=`payment_id:amount`; trim on each call).
- Thresholds = min(static cap from YAML, dynamic: mean + k·std for the same hour-of-day from `baselines.json` produced by training; k default 4).
- Multi-channel rule: if ≥ `channels_simultaneous_alert` channels exceed their dynamic threshold in the same 60 s → GLOBAL_FROZEN.
- State ladder stored in Redis: `NORMAL → HOLD_NEW → CHANNEL_FROZEN(channel) → GLOBAL_FROZEN`. Escalate on repeated trips.
- Reset: `POST /breaker/reset` requires two distinct operator ids with two separate calls within 10 minutes (two-person rule); logged to audit.
- Env `GUARD_HOUR_OVERRIDE` lets the live demo pretend to be a business hour.

### 5.6 Sensitive operations (`sensitive_ops.py`)
Always HOLD for human review regardless of other checks:
- op_type in `sensitive_ops` list (`grant_permission` is the bank analogue of the EIP-7702 delegation);
- op_type never previously used by that service (from training history + live history);
- new beneficiary (first seen < 24 h) with amount ≥ `new_beneficiary_large_jod`;
- amount ≥ `off_hours_large_jod` outside business hours (Sun–Thu 08:00–16:00 Asia/Amman).

### 5.7 Anomaly detection (`guard/anomaly/`)
- **Markov:** per-service transition matrix over event types (plus op_type/channel tokens), Laplace smoothing. Score = mean negative log-prob of the payment's transitions plus a context token for actor-pair and hour bucket (so a colluding maker/checker pair acting at an unusual hour scores high — scenario 9).
- **IsolationForest:** per-service per-minute features: count, sum, distinct beneficiaries, new op types, new beneficiaries, hour, distinct channels, distinct actors.
- `train.py`: trains on days 1–N from `offline_generator.py`, calibrates thresholds on a held-out day so that the HOLD rate from the model ≤ 0.4 %; writes `models/*.joblib`, `thresholds.json`, `baselines.json`.
- Output: `score`, `is_anomalous`, `top_factors` (human-readable). The model can only add reasons → HOLD; it never BLOCKs on its own (auditability).

### 5.8 Decision orchestration (`decision.py`) — order is intentional (cheap deterministic first, model last)
```python
def authorize(req, ctx):
    if not provenance.trusted(ctx.client_cn, ctx.client_ip, req.op_type):
        return block("UNTRUSTED_SOURCE")
    sm = state_machine.evaluate(chain(req.payment_id), policy, now())
    if not sm.ok:
        return block(*sm.reason_codes)
    if not idempotency.claim(req.payment_id):
        return block("DUPLICATE_SIGN_REQUEST")
    trip = circuit_breaker.check_and_record(req)
    if trip.level >= CHANNEL_FROZEN:
        return freeze(trip.reason_codes)
    reasons = []
    if trip.level == HOLD_NEW:
        reasons += trip.reason_codes
    reasons += sensitive_ops.check(req)
    a = anomaly.score(req)
    if a.is_anomalous:
        reasons.append("UNUSUAL_SEQUENCE")
    return hold(reasons) if reasons else allow()
```
- Decisions: `ALLOW`, `HOLD`, `BLOCK`, `FREEZE`. Every decision is written to the audit log **before** responding. Response includes `decision`, `reason_codes`, `reasons_ar`, `reasons_en`, `risk_score`, `latency_ms`.
- On ALLOW the guard emits SIGN_REQUESTED, mints the signer token, and calls the signer over mTLS (CN=guard).
- HOLD → row in `review_queue`; `POST /review/{id}` with `reviewer_id` and `approve|reject` (reviewer ≠ maker/checkers; sensitive ops need two reviewers). Approved holds are then forwarded to the signer.
- Guard internal exception → BLOCK with `GUARD_ERROR` (fail-closed), never ALLOW.

Reason texts (`reasons.py`) — examples (Arabic + English): `UNTRUSTED_SOURCE`: "Untrusted source", `INCOMPLETE_CHAIN`: "Incomplete or out-of-order approval chain", `MAKER_IS_CHECKER`: "Maker cannot approve their own operation", `BAD_EVENT_SIGNATURE`: "Invalid event signature", `DUPLICATE_SIGN_REQUEST`: "Payment has already been requested for signing", `VELOCITY_EXCEEDED`: "Velocity limit exceeded", `MULTI_CHANNEL_OUTFLOW`: "Simultaneous outflow across multiple channels", `SENSITIVE_OP`: "Sensitive operation requires human approval", `UNUSUAL_SEQUENCE`: "Unusual sequence", `STEP_TIMEOUT`, `NEW_OP_TYPE`, `NEW_BENEFICIARY_LARGE`, `OFF_HOURS_LARGE`, `GUARD_ERROR`.

### 5.9 Audit log (`audit_log.py`)
- Postgres table `audit_log(id bigserial, ts, payment_id, decision, reason_codes jsonb, request jsonb, prev_hash char(64), hash char(64))`, `hash = sha256(prev_hash || canonical_json(row_without_hash))`, genesis prev_hash = 64 zeros.
- Serialise appends with `pg_advisory_xact_lock`.
- Trigger rejecting UPDATE/DELETE for the app role; the guard's DB role has INSERT/SELECT only.
- `scripts/verify_audit.py` recomputes the chain and reports the first broken row (scenario 12 tampers as superuser, bypassing the trigger, and must be detected).
- Dashboard shows current head hash.

### 5.10 `guard/policies.yaml`
```yaml
workflows:
  outgoing_transfer:
    states: [CREATED, VALIDATED, APPROVED, LIMIT_CHECKED, SIGN_REQUESTED]
    emitters: {CREATED: payments_svc, VALIDATED: payments_svc, APPROVED: approvals_svc, LIMIT_CHECKED: limits_svc}
    maker_checker: true
    dual_approval_above_jod: 50000
    max_seconds_between_steps: 3600
    max_seconds_limit_to_sign: 300
  salary_batch:
    states: [CREATED, VALIDATED, APPROVED, LIMIT_CHECKED, SIGN_REQUESTED]
    emitters: {CREATED: payroll_svc, VALIDATED: payroll_svc, APPROVED: approvals_svc, LIMIT_CHECKED: limits_svc}
    maker_checker: true
    dual_approval_above_jod: 200000
    max_seconds_limit_to_sign: 600

services:
  payments_svc: {allowed_ops: [outgoing_transfer], channels: [swift, rtgs, cliq]}
  payroll_svc:  {allowed_ops: [salary_batch], channels: [payroll]}

circuit_breaker:
  windows_seconds: [60, 600]
  per_account_max_jod_60s: 100000
  per_channel_max_jod_60s: 250000
  global_max_jod_60s: 1000000
  dynamic_k_std: 4
  channels_simultaneous_alert: 3

sensitive_ops: [grant_permission, change_limit, add_beneficiary_bulk]
sensitive_rules:
  new_beneficiary_large_jod: 20000
  off_hours_large_jod: 50000
  business_hours: {days: [sun, mon, tue, wed, thu], start: "08:00", end: "16:00", tz: Asia/Amman}

anomaly:
  enabled: true
  thresholds_file: guard/anomaly/models/thresholds.json
```
Policy is validated at startup (pydantic); invalid policy → guard refuses to start. Policy hot-reload is NOT required; policy changes require restart (document as two-person controlled change).

### 5.11 Simulator
- `offline_generator.py --days 14 --seed 42`: realistic business day — Sun–Thu, peaks 09:00–12:00, log-normal amounts per channel (CliQ small, RTGS/SWIFT large), month-end payroll, realistic maker/checker pairs, ~5k–20k payments/day. Output Parquet/CSV event logs with simulated timestamps (used for training and baselines only).
- `normal_day.py --rate 10 --duration 600`: live traffic through the real services at a sustainable rate.

### 5.12 Attacks
- `binance_replay.py`: starts the `rogue` container (compose profile `attack`, built from `simulator/attacks/rogue/Dockerfile` — a different image) that has a **copy of `payments_svc`'s client cert and Ed25519 key** ("stolen credentials"). It fires concurrent sign requests across swift, rtgs, cliq for `--duration` seconds to attacker beneficiaries, with no approval chain. In legacy mode it calls the signer directly; in guarded mode it calls the guard (it has no other route).
- `scenarios.py`: programmatic generators for scenarios 2–9 and 12.
- Loss accounting: sum of SETTLED amounts to `is_attacker` beneficiaries; time from first malicious request to first BLOCK/FREEZE.

### 5.13 Dashboard (`dashboard/app.py`, Streamlit, Arabic RTL, auto-refresh 1 s)
- Live decisions table (time, payment, service, channel, amount, decision with colour, Arabic reason).
- Counters: stolen amount (loss), protected amount (blocked/frozen amount), decisions per type, p95 guard latency.
- Circuit breaker state per channel + global, with two-person reset buttons.
- Review queue with approve/reject.
- Audit chain head hash + "verify chain" button.
- Mode banner: legacy vs guarded.

---

## 6. docker-compose
Services: `redis`, `postgres`, `docker-proxy` (read-only), `payments_svc`, `approvals_svc`, `limits_svc`, `payroll_svc`, `signer_gateway` + `signer_nginx`, `guard` + `guard_nginx`, `dashboard`, `simulator` (one-shot), `rogue` (profile `attack`). Two networks: `bank_net` and `guard_internal` (guard reachable only via its nginx). Healthchecks on all. Secrets (certs/keys) mounted read-only per service — each service only gets its own private key. No external network needed at runtime (build may pull images once; document `make prefetch`).

## 7. Makefile targets
`make setup` (certs, keys, build, pin images, init DB), `make up`, `make down`, `make train` (offline generator + training), `make sim`, `make baseline`, `make guarded`, `make demo` (sequence for the live demo, see docs/DEMO.md), `make test` (unit + scenarios), `make test-int` (needs compose up), `make bench` (Locust headless, writes p95 to results), `make report`, `make verify-audit`.

---

## 8. Tests — 12 scenarios (each an automated pytest with a fixed expected outcome)

| # | Scenario | Control | Expected |
|---|---|---|---|
| 1 | Rogue container with valid stolen credentials requests signing (Binance) | Provenance | BLOCK on first request |
| 2 | Approved but compromised service requests signing without approval | State machine | BLOCK |
| 3 | Maker approves own payment | Maker/Checker | BLOCK |
| 4 | Forged APPROVED event with wrong signature | Event signing | BLOCK |
| 5 | Same payment resubmitted for signing | Idempotency | BLOCK |
| 6 | Many small amounts under per-tx limits from many accounts | Breaker + model | HOLD then FREEZE |
| 7 | Simultaneous outflow on ≥3 channels | Breaker | automatic GLOBAL freeze |
| 8 | grant_permission / change_limit | Sensitive ops | HOLD for human |
| 9 | Two colluding employees, valid approvals, unusual hour & sequence | Model | HOLD for review |
| 10 | Unseen normal business day | All | ALLOW, holds < 0.5 % |
| 11 | Guard down / not responding | Fail-closed | signer rejects everything |
| 12 | Delete or modify a row in audit log | Hash chain | break detected at exact row |

Also unit tests for: canonical JSON + signature round trip, every state-machine rule, sliding window math, two-person reset, audit chain, policy validation, reason texts exist for every code.

## 9. Metrics (`scripts/report.py` → `results/metrics.md`)
| Metric | How | Target |
|---|---|---|
| Amount stolen before stop | same attack, legacy vs guarded | < 1 % of legacy |
| Detection time | first malicious request → first BLOCK/FREEZE | < 5 s |
| False positives | % HOLD on unseen normal day | < 0.5 % |
| Added latency | `/authorize` p95 under Locust | < 50 ms |
Report honest numbers even if a target is missed; state that data is simulated.

---

## 10. Milestones and acceptance criteria

**M0 — Skeleton (day 1):** repo layout, pyproject, ruff, Makefile, compose with redis/postgres, `init.sql`, cert & key generation scripts, common event/signing library with unit tests.
✅ `make setup && make up` healthy; signing round-trip tests pass.

**M1 — Mock bank (day 1):** payments, approvals, limits, payroll, signer (legacy mode), ledger, event recorder.
✅ One payment goes CREATED→SETTLED end-to-end via an integration test.

**M2 — Simulator + attack baseline (day 2):** offline generator, live `normal_day.py`, rogue image, `binance_replay.py`, `run_baseline.py`.
✅ Baseline attack succeeds in legacy mode and `results/baseline.json` shows loss in JOD and duration.

**M3 — Guard deterministic controls (days 3–4):** nginx mTLS, attestor, provenance, state machine, idempotency, signer guarded mode + token, circuit breaker, sensitive ops, audit log, review queue.
✅ Scenarios 1–5, 7, 8, 11, 12 pass. Binance replay is blocked on first request.

**M4 — AI (day 5):** Markov + IsolationForest, training, threshold calibration, baselines for breaker.
✅ Scenarios 6, 9, 10 pass; held-out-day hold rate reported.

**M5 — Dashboard, benchmarks, report (days 6–7):** Streamlit dashboard, Locust, `report.py`, `docs/DEMO.md` (exact 3-minute live demo script: normal traffic → attack with guard off, loss climbs → attack with guard on, instant block then freeze with Arabic reasons), screen-recording instructions for a backup video.
✅ `make demo` runs the full story; `results/metrics.md` has all four metrics and the 12-scenario table.

**M6 — Optional (only if all above is green):** Cosign image signing check, OPA policy backend, Arabic LLM explanation of decisions (local model only, behind a flag).

---

## 11. Engineering rules
- Security by default: no secrets in git (generated into `infra/secrets/`, gitignored); each container only mounts its own key; guard has no signing keys of the bank; least-privilege DB roles.
- Structured JSON logs with `payment_id` and `trace_id` everywhere.
- Deterministic randomness via `--seed`.
- Type hints everywhere; small pure functions for rules so they are unit-testable without Docker.
- Keep the guard independent of the bank code (it may import only `bank/common/events.py` signing utilities or a copied minimal version) — the selling point is that it drops in front of any existing gateway.
- README must explain: the problem, architecture diagram (Mermaid), how to run, how to change policy without code, limitations (doesn't stop the initial intrusion; colluding maker+checker only caught by model/breaker; guard itself is a high-value target → separate infra, identity and two-person policy changes).
