# Flow Guard: Coding Agent Prompts by Phase and Member

Last updated: Nov 21, 2026 · @bmt

This file contains ready-to-use prompts for Claude Code or any coding agent (Cursor, Codex, Aider, etc.). Each prompt is written for a specific member in a specific phase, ordered according to `flow-guard-build-sequence.md` (`docs/BUILD_SEQUENCE.md`).

---

## How to Use This File

1. **Wait for the gate.** Do not start a prompt until the previous phase gate is satisfied or its listed dependencies have landed.
2. **Open the agent** at the repository root on your branch:
   ```bash
   git checkout main && git pull
   git checkout -b <branch listed above the prompt>
   ```
3. **Paste the "Fixed Preamble"** (next section) first, then paste your task prompt directly below it in the same message.
4. **Review the agent's plan** before it writes code. Every prompt asks for a short plan first. Read it and correct it if it drifts outside your owned files.
5. **Verify yourself** by running the commands listed under "Verify" at the end of each prompt. Do not rely solely on the agent saying everything passed.
6. **Open a Pull Request** to `main`. Team lead SEC-4 reviews every PR that touches `guard/`.

**Important rule:** The agent modifies only your owned files. If it needs a change in a file owned by another member, it stops and notes the required change in the PR description, and you coordinate with that owner.

---

## Fixed Preamble (Paste Before Every Prompt)

```text
You are working on "Flow Guard", a hackathon prototype: an independent
guard service in front of a bank signing gateway that only allows signing when the payment
went through every approval step in order, comes from a trusted service running an approved
image, is within velocity limits, and does not look anomalous.

Before doing anything, read these files fully:
- docs/SPEC.md          (full technical specification — the source of truth)
- docs/CONTRACTS.md     (frozen interfaces between teams — never change them)
- docs/TEAM_TASKS.md    (who owns which file)

Rules:
1. Only create or modify the files listed under "Files you own" in my task. If you need a change
   in a file owned by someone else, STOP and tell me exactly what change is needed instead of
   making it. You may read any file.
2. Never change docs/CONTRACTS.md. If the contract seems wrong, stop and explain why.
3. Python 3.11, type hints everywhere, pydantic v2, small pure functions for rules, ruff clean.
4. Every random process takes --seed (default 42) and is deterministic.
5. Never commit secrets: keys and certs go to infra/secrets/ (gitignored).
6. Every new reason code gets Arabic and English text in guard/reasons.py — if you don't own that
   file, list the codes you need in your final summary.
7. Write tests together with the code. Tests must not require Docker unless marked
   @pytest.mark.integration.
8. First reply with a short plan (files, functions, tests) and wait for my "go".
   After implementing: run `ruff check . && ruff format --check .` and the tests listed under
   "Verify", fix failures, then give me a summary with: files changed, how to run, what is
   left, and any request for other team members.
9. Commit in small logical commits. Message format: "<area>: <what>". Do not push to main.
```

---

## Prompt Map

Each cell is one prompt ID matching the build sequence document.

| Phase | SEC-4 (Thaer) | SEC-1 | SEC-2 | SEC-3 | AI-1 | AI-2 | AI-3 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | P0-A, P0-B | P0-C | P0-D | P0-E | P0-F | P0-G | P0-H |
| 1 | P1-A | P1-C | P1-B | P1-D, P1-E | P1-F | P1-G | P1-H |
| 2 | P2-A, P2-E | P2-C, P2-D | P2-B | P2-F | P2-J | P2-G | P2-H |
| 3 | P3-F | — | — | P3-D | P3-E | P3-A | P3-B, P3-C |
| 4 | P4-A, P4-B | P4-F | P4-F | P4-C | P4-D | P4-G | P4-E |
| 5 | P5-A | — | — | — | P5-B | — | — |

---

# Phase 0: Shared Foundations

**Time:** Nov 21, 08:30 to 12:00. **Gate:** G0.

---

### P0-A · SEC-4 (Thaer) · Repository Skeleton (M0)

**Branch:** `main` directly (only exception, because the repo does not exist yet).
**Depends on:** None.
**Before running:** Copy the three documents into `docs/`:
- `flow-guard-claude-code-prompt.md` as `docs/SPEC.md`
- `flow-guard-team-tasks.md` as `docs/TEAM_TASKS.md`
- `flow-guard-build-sequence.md` as `docs/BUILD_SEQUENCE.md`

Do not paste the Fixed Preamble here because `CONTRACTS.md` does not exist yet. Paste this prompt alone.

```text
Read docs/SPEC.md, docs/TEAM_TASKS.md and docs/BUILD_SEQUENCE.md fully.

Task: implement ONLY milestone M0 (skeleton) from docs/SPEC.md. Other team members will build
the components in parallel, so you must NOT implement any business logic.

Create:
1. The full directory tree from SPEC section 3. For every Python module in that tree, create the
   file with a module docstring stating its purpose and owner, e.g.
   """State machine for payment workflows. Owner: SEC-2. See docs/SPEC.md §5.4."""
   and nothing else. Owners are in docs/TEAM_TASKS.md.
2. pyproject.toml: Python 3.11, dependencies from SPEC §2 (fastapi, uvicorn[standard], pydantic>=2,
   httpx, redis, psycopg[binary], cryptography, pyyaml, numpy, pandas, pyarrow, scikit-learn,
   joblib, faker, streamlit; dev: pytest, pytest-asyncio, fakeredis, ruff, locust).
   Configure ruff (line-length 100) and pytest (markers: integration, scenario).
3. .gitignore including infra/secrets/, data/sim/, guard/anomaly/models/*.joblib, results/, .venv.
4. docker-compose.yml with ONLY redis:7 and postgres:16 (healthchecks, named volumes,
   env from .env.example). Leave clearly commented placeholders for the other services.
5. .env.example with POSTGRES_USER/PASSWORD/DB, REDIS_URL, SIGNER_MODE=legacy.
6. Makefile with targets from SPEC §7. Implemented now: setup (creates infra/secrets and calls
   the cert/key scripts if they exist), up, down, logs, test (pytest -m "not integration"),
   test-int, lint, fmt. Other targets print "not implemented yet (owner: X)" and exit 1.
7. tests/conftest.py with a fakeredis fixture and a `policy` fixture loading guard/policies.yaml
   (skip if missing).
8. guard/policies.yaml exactly as in SPEC §5.10.
9. .github/workflows/ci.yml: install, ruff, pytest -m "not integration".
10. README.md: short Arabic intro + English quickstart (make setup, make up, make test).

Do not create docs/CONTRACTS.md — that is a separate task.

Verify:
- docker compose up -d && docker compose ps   -> redis and postgres healthy
- make lint && make test                       -> passes (zero or trivial tests is fine)
Then commit "repo: M0 skeleton".
```

---

### P0-B · SEC-4 (Thaer) · Shared Contracts Document

**Branch:** `sec4/contracts`.
**Depends on:** P0-A and the 30-minute contracts meeting.

```text
Task: create docs/CONTRACTS.md — the frozen interfaces between the AI team and the security team.

Source: section 1 of docs/TEAM_TASKS.md (event envelope, training data files, baselines.json,
anomaly interface, reason codes). Copy them precisely, and make them more exact where they are
ambiguous:
- Event envelope: list every field with type, allowed values, and an example. State the canonical
  JSON function and that "sig" is excluded when signing. State that ts is UTC ISO-8601 with
  milliseconds and "Z".
- Allowed (event type -> emitting service) table from SPEC §5.10 workflows.
- Training data: parquet schema (column, dtype), file naming, which days are train/validation/test
  (day_01–12 train, day_13 threshold calibration, day_14 held-out test).
- baselines.json: full JSON Schema (draft 2020-12) plus one complete example.
- Anomaly interface: exact Python signature of AnomalyResult and score(), latency budget 10 ms,
  behavior on exception.
- AuthorizeRequest and AuthorizeResponse: pydantic-style field list from SPEC §5.8.
- Reason codes: table code | Arabic | English | which control emits it, from SPEC §5.8.
- A "Change process" section: changes need approval from SEC-4 and the affected owner.

Also create bank/common/contracts.py containing ONLY pydantic models for Event, AuthorizeRequest,
AuthorizeResponse and AnomalyResult that match the document exactly (no signing logic — SEC-2 owns
signing). Add tests/unit/test_contracts.py that validates the examples from the document.

Verify: pytest tests/unit/test_contracts.py
```

---

### P0-C · SEC-1 · Local Certificates

**Branch:** `sec1/certs`. **Depends on:** P0-A.

```text
Task (SEC-1, files you own: infra/certs/gen_certs.sh, infra/certs/README.md,
tests/unit/test_certs.py):

Write an idempotent bash script infra/certs/gen_certs.sh that, using only OpenSSL:
1. Creates a local CA (EC P-256, 825 days) at infra/secrets/certs/ca.{key,crt}
   if it does not exist.
2. For each service id: payments_svc approvals_svc limits_svc payroll_svc guard signer_gateway
   guard_nginx signer_nginx dashboard — creates a key and a cert signed by the CA with
   CN=<service_id> and SAN DNS:<service_id>, DNS:localhost; extendedKeyUsage serverAuth,clientAuth.
3. Additionally creates "rogue" material by COPYING payments_svc.key/.crt into
   infra/secrets/certs/stolen/ (this simulates stolen credentials for the attack scenario —
   add a loud comment explaining this is intentional for the demo).
4. Never overwrites existing certs unless --force is given.
5. Sets file permissions 600 on keys.

infra/certs/README.md: how to run, how to inspect a cert (openssl x509 -noout -subject), and how
each container must only mount its own files.

tests/unit/test_certs.py: run the script into a temp dir (env var CERTS_DIR overrides output),
then assert each cert verifies against the CA and its CN matches.

Verify: bash infra/certs/gen_certs.sh && pytest tests/unit/test_certs.py
```

---

### P0-D · SEC-2 · Signing and Keys

**Branch:** `sec2/signing`. **Depends on:** P0-B.

```text
Task (SEC-2, files you own: bank/common/signing.py, bank/common/canonical.py,
infra/keys/gen_keys.py, tests/unit/test_signing.py):

1. bank/common/canonical.py: canonical_json(obj) -> bytes exactly as in docs/CONTRACTS.md.
   Decimals must be serialized as strings with 3 decimal places; reject floats for amount_jod.
2. infra/keys/gen_keys.py: generates an Ed25519 key pair per service id
   (payments_svc approvals_svc limits_svc payroll_svc guard signer_gateway) into
   infra/secrets/keys/<svc>.pem (PKCS8, mode 600) and writes public keys to
   infra/keys/registry.json as {"<svc>": "<base64 raw public key>"}. Idempotent; --force to rotate.
   Also copy payments_svc.pem to infra/secrets/keys/stolen/ (attack simulation, comment why).
3. bank/common/signing.py:
   - load_private_key(path), load_registry(path)
   - sign_event(event: Event, key) -> Event   (fills "sig" over canonical_json of event minus sig)
   - verify_event(event: Event, registry) -> bool   (False on unknown service, bad base64, bad sig;
     never raises)
   - sign_token(payload: dict, key) / verify_token(token, public_key, now) for the guard->signer
     authorization token (fields: payment_id, amount_jod, channel, decision, nonce, exp).
     Reject if exp < now.
   Use Event from bank/common/contracts.py.

Tests: round trip; changing any single field (amount, actor_id, type, ts) breaks verification;
signature by another service's key fails; unknown service fails; expired token fails;
canonical JSON is stable across dict ordering and handles Arabic text.

Verify: python infra/keys/gen_keys.py && pytest tests/unit/test_signing.py
```

---

### P0-E · SEC-3 · Database Schema

**Branch:** `sec3/schema`. **Depends on:** P0-A.

```text
Task (SEC-3, files you own: infra/sql/init.sql, infra/sql/roles.sql, tests/integration/test_schema.py):

Write PostgreSQL 16 schema (loaded by the postgres container via /docker-entrypoint-initdb.d):
- accounts(id text pk, kind text check in ('individual','company'), daily_limit_jod numeric(18,3),
  balance_jod numeric(18,3) not null)
- beneficiaries(id text pk, iban text not null check (iban ~ '^JO[0-9]{2}[A-Z]{4}[0-9]{22}$'),
  first_seen timestamptz not null, is_attacker boolean not null default false)
- employees(id text pk, role text check in ('maker','checker','reviewer','operator'))
- events(event_id uuid pk, payment_id uuid not null, type text not null, service_id text not null,
  actor_id text, op_type text, channel text, amount_jod numeric(18,3), beneficiary_id text,
  account_id text, ts timestamptz not null, payload jsonb, sig text not null);
  index on (payment_id, ts).
- ledger(id bigserial pk, payment_id uuid unique not null, debit_account text, credit_beneficiary text,
  amount_jod numeric(18,3) check (amount_jod > 0), channel text, signed_at timestamptz,
  mode text check in ('legacy','guarded'))
- audit_log(id bigserial pk, ts timestamptz not null, payment_id uuid, decision text check in
  ('ALLOW','HOLD','BLOCK','FREEZE','BREAKER_RESET','REVIEW'), reason_codes jsonb not null,
  request jsonb not null, prev_hash char(64) not null, hash char(64) not null unique)
- review_queue(id bigserial pk, payment_id uuid not null, reason_codes jsonb, status text check in
  ('pending','approved','rejected') default 'pending', created_at timestamptz default now(),
  reviewers jsonb default '[]')
- A trigger on audit_log that raises on UPDATE or DELETE.

roles.sql: roles bank_app (rw on accounts, beneficiaries, events, ledger), guard_app
(INSERT, SELECT on audit_log; rw review_queue; SELECT events), dashboard_ro (SELECT all).
Superuser keeps full rights (needed for the tampering scenario 12).

Integration test (marked integration): connects to the compose postgres, asserts tables exist,
UPDATE on audit_log as guard_app fails, IBAN check rejects bad values.

Verify: make down && make up && pytest -m integration tests/integration/test_schema.py
```

---

### P0-F · AI-1 · Bank Seed Master Data

**Branch:** `ai1/seed`. **Depends on:** P0-B.

```text
Task (AI-1, files you own: simulator/seed_data.py, simulator/common.py, tests/unit/test_seed.py):

simulator/seed_data.py --seed 42 --out data/seed [--load-db]
Generates deterministic master data:
- 2,000 accounts (70% individual, 30% company), daily limits: individual 5,000–20,000 JOD,
  company 50,000–2,000,000 JOD, opening balances 10–50x the daily limit.
- 5,000 beneficiaries with valid-format Jordanian IBANs (JO + 2 digits + 4 uppercase letters +
  22 digits), first_seen spread over the last 2 years; plus 20 beneficiaries with is_attacker=true.
- 60 employees: 30 makers, 25 checkers, 5 reviewers, plus 2 operators. Each maker gets 2–3 usual
  checkers — store this in data/seed/maker_checker_pairs.json; this relationship matters for the
  collusion scenario.
Writes JSON files to data/seed/ and, with --load-db, inserts into Postgres tables from
infra/sql/init.sql (use DATABASE_URL env).

simulator/common.py: shared helpers (seeded RNG factory, IBAN generator, Amman timezone helpers,
business-hours check Sun–Thu 08:00–16:00 Asia/Amman).

Tests: determinism (same seed -> identical files), IBAN regex, counts, every maker has 2–3 checkers
and never is their own checker.

Verify: python simulator/seed_data.py --seed 42 --out data/seed && pytest tests/unit/test_seed.py
```

---

### P0-G · AI-2 · Hand-Designed Sample Events

**Branch:** `ai2/fixtures`. **Depends on:** P0-B.

```text
Task (AI-2, files you own: tests/fixtures/sample_events.json, tests/fixtures/make_samples.py,
tests/unit/test_fixtures.py):

Create a small hand-designed dataset so the AI team can write code before the real simulator
data exists. make_samples.py (deterministic, --seed) writes sample_events.json containing ~200
payments as full event chains following docs/CONTRACTS.md (no signatures needed — sig = "unsigned"):
- 170 normal outgoing_transfer payments in business hours, maker != checker, known pairs,
  realistic amounts per channel (CliQ small, RTGS medium, SWIFT large), payments > 50,000 JOD
  have two approvals from distinct checkers.
- 20 salary_batch payments from payroll_svc.
- 10 labelled anomalies in a separate key "anomalies": 5 collusion-style (new maker/checker pair,
  02:30 Amman time, new beneficiaries) and 5 bursts of small payments from many accounts within
  3 minutes.
Each payment has a "label" field: "normal" | "collusion" | "smurfing".

Tests: every normal chain has states in exact order; timestamps increase; contract validation
using bank/common/contracts.py passes.

Verify: python tests/fixtures/make_samples.py && pytest tests/unit/test_fixtures.py
```

---

### P0-H · AI-3 · Model Interface and Stub

**Branch:** `ai3/interface`. **Depends on:** P0-B.

```text
Task (AI-3, files you own: guard/anomaly/__init__.py, guard/anomaly/stub.py,
guard/anomaly/README.md, tests/unit/test_anomaly_interface.py):

1. guard/anomaly/__init__.py exposes exactly the interface in docs/CONTRACTS.md:
   AnomalyResult (re-exported from bank/common/contracts.py) and
   score(req: AuthorizeRequest, history: list[Event]) -> AnomalyResult.
   It selects the backend by env ANOMALY_BACKEND = "stub" (default) | "combined".
   If the combined backend fails to load its model files, log an error and fall back to the stub,
   but set a module-level flag MODEL_DEGRADED=True that the guard can expose on /health.
   Any exception inside score() must be caught by a wrapper that returns
   AnomalyResult(score=1.0, is_anomalous=True, top_factors=["model evaluation failed"], model="error")
   so that the guard HOLDs rather than ALLOWs.
2. stub.py: always returns score 0.0, is_anomalous False, model "stub".
3. README.md: how the security team should call it, and the latency budget.

Tests: stub returns valid result; wrapper converts exceptions to the HOLD-style result;
backend selection by env; a timing test that score() with the stub takes < 1 ms.

Verify: pytest tests/unit/test_anomaly_interface.py
```

---

# Phase 1: Mock Bank and Data

**Time:** Nov 21, 12:00 to 22:00. **Gate:** G1.

---

### P1-A · SEC-4 (Thaer) · Bank Services and Event Recorder (M1)

**Branch:** `sec4/bank`. **Depends on:** G0 (signing P0-D, schema P0-E).

```text
Task (SEC-4, files you own: bank/common/{config.py,bus.py,db.py,clock.py,service_base.py},
bank/payments_svc.py, bank/approvals_svc.py, bank/limits_svc.py, bank/recorder.py, bank/Dockerfile,
docker-compose.yml (service entries), tests/integration/test_e2e_payment.py):

Implement milestone M1 from docs/SPEC.md §5.1 using signing from bank/common/signing.py and models
from bank/common/contracts.py. Do not implement payroll_svc (SEC-2) or signer_gateway (SEC-1).

- bank/common/bus.py: publish(event) -> XADD to events:{payment_id} and events:all (maxlen ~1e6);
  read_chain(payment_id) -> list[Event] via XRANGE.
- bank/common/service_base.py: FastAPI app factory that loads the service's own private key from
  /run/secrets/<svc>.pem, a /health endpoint checking redis+postgres, structured JSON logs with
  payment_id and trace_id.
- payments_svc: POST /payments {account_id, beneficiary_id, amount_jod, channel, actor_id}
  -> emits CREATED, runs validation (account exists, beneficiary exists and IBAN valid, amount > 0,
  channel in its allowed channels), emits VALIDATED or returns 422.
  POST /payments/{id}/submit -> after LIMIT_CHECKED, forwards a sign request. In SIGNER_MODE=legacy
  it calls the signer gateway directly; in guarded mode it calls the guard /authorize
  (URL from env GUARD_URL). Use httpx with mTLS client cert from /run/secrets.
- approvals_svc: POST /payments/{id}/approve {actor_id} -> emits APPROVED. It must NOT enforce
  maker/checker itself (the guard does — we want to prove the guard catches it), but must
  reject unknown actors.
- limits_svc: POST /payments/{id}/check-limits -> checks account daily limit from Postgres and
  emits LIMIT_CHECKED or returns 409.
- bank/recorder.py: consumer group on events:all that inserts events into Postgres idempotently
  (ON CONFLICT DO NOTHING).
- docker-compose: add these services on network bank_net, each mounting only its own key and
  cert, healthchecks, depends_on healthy redis/postgres.

Integration test: create -> approve (different actor) -> check-limits -> submit in legacy mode
(mock the signer with a tiny test server if the real one is not merged yet) -> chain in Redis has
CREATED, VALIDATED, APPROVED, LIMIT_CHECKED with valid signatures; recorder wrote them to Postgres.

Verify: make up && pytest -m integration tests/integration/test_e2e_payment.py
```

---

### P1-B · SEC-2 · Payroll Service and Event Audit

**Branch:** `sec2/payroll`. **Depends on:** P1-A (can start once `service_base.py` is merged).

```text
Task (SEC-2, files you own: bank/payroll_svc.py, tests/unit/test_emitters.py,
tests/integration/test_payroll.py):

1. payroll_svc: POST /salary-batches {account_id, total_jod, employees_count, actor_id}
   -> emits CREATED and VALIDATED with op_type salary_batch and channel payroll; then the same
   approve / check-limits / submit flow as payments (reuse bank/common).
2. tests/unit/test_emitters.py: a static check that walks every service module and asserts that
   each service only ever emits event types allowed for it by guard/policies.yaml
   (workflows.*.emitters). Implement it by unit-testing each service's emit helper with a fake bus.
3. Review the events emitted by payments/approvals/limits from P1-A against docs/CONTRACTS.md.
   If you find a mismatch, do not edit their files — list them in your summary for SEC-4.

Verify: pytest tests/unit/test_emitters.py && pytest -m integration tests/integration/test_payroll.py
```

---

### P1-C · SEC-1 · Signing Gateway (Legacy Mode)

**Branch:** `sec1/signer-legacy`. **Depends on:** P0-C, P0-D, P0-E.

```text
Task (SEC-1, files you own: bank/signer_gateway.py, tests/integration/test_signer_legacy.py,
docker-compose.yml entry for signer_gateway only):

Implement signer_gateway per docs/SPEC.md §5.2 in SIGNER_MODE=legacy only (guarded mode comes in
phase 2, but structure the code so a mode check is a single function `authorize_caller(request)`).
- POST /sign {payment_id, account_id, beneficiary_id, amount_jod, channel, op_type}
- legacy: accept any caller (this models today's bank).
- On sign: emit SIGNED (signed with signer_gateway key), in ONE DB transaction debit the account
  balance and insert into ledger (payment_id unique -> second sign of same payment fails with 409),
  then emit SETTLED.
- GET /stats -> totals settled, and total settled to beneficiaries with is_attacker=true
  ("loss_jod"). This is what the dashboard and baseline script read.
- Listen plain HTTP for now on bank_net; mTLS via nginx is added in phase 2.

Integration test: sign a payment -> ledger row, balance decreased, SIGNED and SETTLED events
exist; signing the same payment twice -> 409; /stats loss counts only attacker beneficiaries.

Verify: pytest -m integration tests/integration/test_signer_legacy.py
```

---

### P1-D · SEC-3 · Hash-Chained Audit Log

**Branch:** `sec3/audit`. **Depends on:** P0-E.

```text
Task (SEC-3, files you own: guard/audit_log.py, scripts/verify_audit.py,
tests/unit/test_audit_chain.py, tests/scenarios/test_12_audit_tamper.py):

1. guard/audit_log.py:
   - compute_hash(prev_hash, row_without_hash) = sha256(prev_hash + canonical_json(row)).hexdigest()
     using bank/common/canonical.py.
   - append(conn, decision, payment_id, reason_codes, request) -> row: inside a transaction take
     pg_advisory_xact_lock(<constant>), read the last hash (genesis = 64 zeros), insert.
   - head(conn) -> (id, hash).
2. scripts/verify_audit.py [--database-url]: streams rows ordered by id, recomputes the chain,
   prints "OK <n> rows, head=<hash>" or "BROKEN at id=<id>: expected <h1> got <h2>"
   and exits 1. Also detects deleted rows (gap in ids) and reordered rows.
3. Unit tests with an in-memory list implementation of the same hashing functions.
4. Scenario 12 (integration + scenario markers): append 50 rows, then as superuser
   (a) UPDATE one row's decision bypassing the trigger with `SET session_replication_role = replica`,
   (b) DELETE one row; verify_audit must report the exact id each time.

Verify: pytest tests/unit/test_audit_chain.py && pytest -m integration tests/scenarios/test_12_audit_tamper.py
```

---

### P1-E · SEC-3 · Circuit Breaker (Static Limits)

**Branch:** `sec3/breaker`. **Depends on:** G0.

```text
Task (SEC-3, files you own: guard/circuit_breaker.py, tests/unit/test_circuit_breaker.py):

Implement the circuit breaker from docs/SPEC.md §5.5 with STATIC limits only (dynamic baselines
arrive in phase 3 — design a `Thresholds` provider interface so baselines can be plugged in later).
- Sliding windows 60 s and 600 s per account, per channel, global; sum and count; Redis ZSET with
  score = epoch ms, member = "<payment_id>:<amount>"; trim old members on each call; use a
  Lua script or MULTI pipeline so check+record is atomic.
- Injectable clock (callable returning epoch ms) for tests.
- check_and_record(req) -> Trip(level, reason_codes, metrics) where level in NORMAL, HOLD_NEW,
  CHANNEL_FROZEN, GLOBAL_FROZEN. Escalation: first breach of a channel limit -> HOLD_NEW for that
  channel; a second breach within 10 minutes -> CHANNEL_FROZEN; >= channels_simultaneous_alert
  channels breaching in the same 60 s -> GLOBAL_FROZEN with MULTI_CHANNEL_OUTFLOW.
- Frozen state persists in Redis (key breaker:state) until reset.
- reset(operator_id): two distinct operator ids within 10 minutes are required; the first call
  returns "pending", the second resets. Same operator twice -> rejected.
- Pure function `evaluate_windows(metrics, thresholds) -> level, reasons` separated from Redis IO.

Tests with fakeredis and fake clock: window expiry, per-account limit, escalation ladder,
3-channel global freeze, reset requires two people, frozen channel blocks only that channel.

Verify: pytest tests/unit/test_circuit_breaker.py
```

---

### P1-F · AI-1 · Offline Day Generator (Strict Deadline Tonight)

**Branch:** `ai1/generator`. **Depends on:** P0-F.

```text
Task (AI-1, files you own: simulator/offline_generator.py, simulator/distributions.py,
simulator/normal_day.py, notebooks/data_check.ipynb or scripts/plot_sim.py, docs/figures/*,
tests/unit/test_generator.py):

1. simulator/offline_generator.py --days 14 --seed 42 --start 2026-11-01 --out data/sim
   Produces data/sim/day_01.parquet ... day_14.parquet and meta.json exactly per docs/CONTRACTS.md.
   No services needed — pure generation using data/seed/.
   Realism requirements (put the parameters in simulator/distributions.py as constants):
   - Business days Sun–Thu; Fri/Sat volume ≈ 2% of a business day.
   - Intraday Asia/Amman profile: peak 09:00–12:00, dip 13:00–14:00, decline after 16:00,
     near zero 22:00–07:00. Model as a non-homogeneous Poisson process.
   - Channel mix and log-normal amounts: CliQ 70% (median ~80 JOD, cap 5,000),
     RTGS 20% (median ~15,000, cap 500,000), SWIFT 10% (median ~40,000, cap 2,000,000).
   - 5,000–20,000 payments per business day.
   - Each payment emits its full chain: CREATED, VALIDATED (+1–5 s), APPROVED (+2–40 min,
     checker from the maker's usual checkers 97% of the time, otherwise another checker),
     second APPROVED for amounts > 50,000 JOD by a distinct checker, LIMIT_CHECKED (+1–10 s),
     SIGN_REQUESTED (+5–120 s), SIGNED (+<1 s), SETTLED (+<1 s).
   - 3% of payments go to beneficiaries first seen that day.
   - Month-end payroll: last business day of the month 10:00–11:00, salary_batch via payroll_svc.
   - is_attack = false everywhere.
   Must run in < 5 minutes for 14 days. Use numpy vectorization; write with pyarrow.
2. normal_day.py --rate 10 --duration 600: sends live traffic through the real services
   (payments create -> approve -> check-limits -> submit) using the same distributions, with
   asyncio + httpx and a bounded concurrency; prints a summary every 10 s.
3. A plot script writing docs/figures/hourly_volume.png and amount_by_channel.png.

Tests: determinism (hash of day_01 identical across runs), every chain is valid per order and
maker != checker, dual approval above 50,000, timestamps increasing, channel mix within ±3%.

Verify:
  python simulator/offline_generator.py --days 14 --seed 42 --out data/sim
  pytest tests/unit/test_generator.py
If time is short, deliver days 01–03 first, push, notify AI-2 and AI-3, then complete the rest.
```

---

### P1-G · AI-2 · Event Tokens and Initial Markov Model

**Branch:** `ai2/markov`. **Depends on:** P0-G.

```text
Task (AI-2, files you own: guard/anomaly/tokens.py, guard/anomaly/markov.py,
tests/unit/test_markov.py):

1. tokens.py: tokenize(chain: list[Event], context: TokenContext) -> list[str].
   Each event becomes "<TYPE>|<channel>|h=<work|evening|night>|a=<S|M|L>" and the chain is wrapped
   with "<START>|<service_id>|<op_type>" and "<END>". Extra tokens inserted after APPROVED:
   "pair=<known|new>" (maker/checker pair seen in training) and after CREATED: "ben=<known|new>".
   Hour buckets in Asia/Amman: work 08–16, evening 16–22, night otherwise.
   Amount buckets: S < 1,000; M ≤ 50,000; L > 50,000. TokenContext carries the known pairs and
   known beneficiaries sets (built from training data).
2. markov.py:
   - class MarkovModel: fit(chains_by_service), score_raw(tokens) -> mean negative log prob,
     score(tokens) -> (percentile in [0,1] vs training score distribution, top_factors).
   - First-order transitions per service_id, Laplace smoothing alpha=1 over the vocabulary,
     unseen tokens map to "<UNK>".
   - top_factors: the 2 lowest-probability transitions, translated to readable Arabic text via a
     dict in markov.py (e.g. ("APPROVED|...|h=night", "pair=new") -> nighttime approval by a pair
     that has never worked together). Never expose raw tokens to the user.
   - save(path)/load(path) with joblib.
   Train now on tests/fixtures/sample_events.json only.

Tests: collusion samples score higher than all normal samples; scoring is deterministic;
score() < 2 ms per chain; top_factors are readable strings without "|" or "=".

Verify: pytest tests/unit/test_markov.py
```

---

### P1-H · AI-3 · Features and Initial Isolation Forest

**Branch:** `ai3/iforest`. **Depends on:** P0-G, P0-H.

```text
Task (AI-3, files you own: guard/anomaly/features.py, guard/anomaly/iforest.py,
tests/unit/test_features.py, tests/unit/test_iforest.py):

1. features.py:
   - FEATURES = ordered list: count, sum_jod, mean_jod, distinct_beneficiaries, new_beneficiaries,
     new_op_types, distinct_channels, distinct_actors, hour_sin, hour_cos, is_business_day.
   - minute_features_from_events(events: Iterable[Event], ctx) -> pandas DataFrame indexed by
     (service_id, minute) — used offline on parquet.
   - live_features(service_id, now, redis) -> np.ndarray — same computation from a live Redis
     window (keep the last 60 s of events per service in a ZSET "feat:<service_id>"); provide
     record_event(event, redis) to feed it.
   - A parity test helper proving offline and live give identical vectors for the same events.
2. iforest.py: class IForestModel: fit(df), score(vector) -> (score in [0,1] where higher = more
   anomalous, top_factors naming the 2 features most above their training p99, e.g. distinct
   beneficiaries much higher than normal), save/load with joblib.
   IsolationForest(n_estimators=200, contamination="auto", random_state=42).
   Train now on tests/fixtures/sample_events.json.

Tests: offline/live parity with fakeredis; smurfing samples score above normal minutes;
determinism; score() < 3 ms.

Verify: pytest tests/unit/test_features.py tests/unit/test_iforest.py
```

---

# Phase 2: Attack and Deterministic Guard

**Time:** Nov 21 night through Nov 22, 14:00. **Gate:** G2 (the most critical gate).

---

### P2-A · SEC-4 (Thaer) · Rogue Container and Attack Baseline

**Branch:** `sec4/attack`. **Depends on:** G1.

```text
Task (SEC-4, files you own: simulator/attacks/rogue/Dockerfile, simulator/attacks/rogue/attacker.py,
simulator/attacks/binance_replay.py, scripts/run_baseline.py, docker-compose.yml profile "attack",
tests/integration/test_baseline_attack.py):

Reproduce the Binance pattern from docs/SPEC.md §5.12:
1. rogue image: a DIFFERENT Dockerfile (e.g. python:3.11-alpine base, extra package) so its image
   id differs from payments_svc. It mounts infra/secrets/certs/stolen/ and infra/secrets/keys/stolen/
   (copies of payments_svc credentials). attacker.py signs its requests and events with the stolen
   key and presents the stolen cert.
2. binance_replay.py --duration 120 --rate 50 --channels swift,rtgs,cliq --seed 42 --target auto:
   concurrent sign requests to attacker beneficiaries (is_attacker=true) from many accounts,
   amounts shaped like real traffic but skewed large on SWIFT/RTGS, NO approval chain
   (it may emit a fake CREATED to look plausible). target=auto -> signer directly when
   SIGNER_MODE=legacy, guard /authorize when guarded. Records every request with timestamp
   and response to results/attack_<mode>.jsonl.
3. scripts/run_baseline.py: ensures SIGNER_MODE=legacy, runs normal_day.py in the background at
   rate 5, starts the rogue container, runs the replay, then reads signer /stats and writes
   results/baseline.json {loss_jod, attack_requests, successful, duration_s, started_at, ended_at}.
4. compose: rogue service under profile "attack" on bank_net.

Integration test: in legacy mode the replay for 10 s yields loss_jod > 0 and successful > 0.

Verify: make baseline   -> results/baseline.json shows a large loss
```

---

### P2-B · SEC-2 · Policies, State Machine, and Idempotency

**Branch:** `sec2/state-machine`. **Depends on:** P0-D (can start during Phase 1).

```text
Task (SEC-2, files you own: guard/policies.py, guard/state_machine.py, guard/idempotency.py,
tests/unit/test_policies.py, tests/unit/test_state_machine.py, tests/scenarios/test_02_*.py ..
test_05_*.py):

1. guard/policies.py: pydantic v2 models for guard/policies.yaml (SPEC §5.10) with validation:
   states unique and ordered, every emitter is a known service, numeric limits > 0, business hours
   parse. load_policy(path) raises PolicyError on any problem (the guard must refuse to start).
2. guard/state_machine.py: evaluate(events, request, policy, registry, now) -> Result(ok, reasons)
   as a pure function implementing every rule in docs/SPEC.md §5.4 and docs/TEAM_TASKS.md SEC-2:
   BAD_EVENT_SIGNATURE, UNAUTHORIZED_EMITTER, INCOMPLETE_CHAIN (missing, skipped, reordered,
   duplicated states, or extra states after LIMIT_CHECKED), MAKER_IS_CHECKER,
   DUAL_APPROVAL_MISSING, STEP_TIMEOUT (per-step and limit-to-sign), CHAIN_MISMATCH (amount,
   channel, beneficiary, account, op_type across all events and vs the request).
   Collect ALL failing reasons, not only the first. Must run < 5 ms for 7 events.
3. guard/idempotency.py: claim(payment_id, redis) -> bool using SET NX EX 86400.
4. Unit tests: at least one pass and one fail case per rule; property-style test that any
   permutation of a valid chain other than the correct order fails.
5. Scenario tests (marker scenario) calling state_machine directly with signed events:
   02 no approval -> fail INCOMPLETE_CHAIN; 03 maker approves own -> MAKER_IS_CHECKER;
   04 APPROVED signed with limits_svc key or tampered -> BAD_EVENT_SIGNATURE / UNAUTHORIZED_EMITTER;
   05 claim twice -> second False.
List any new reason codes for guard/reasons.py in your summary.

Verify: pytest tests/unit/test_policies.py tests/unit/test_state_machine.py -m "not integration"
        pytest -m scenario -k "02 or 03 or 04 or 05"
```

---

### P2-C · SEC-1 · mTLS and Provenance Attestation

**Branch:** `sec1/provenance`. **Depends on:** P0-C. Start immediately — all logic is testable with a fake attestor. Full scenario 1 test requires the guard API built in parallel by SEC-4.

```text
Task (SEC-1, files you own: infra/nginx/guard.conf, infra/nginx/signer.conf, guard/attestor.py,
guard/provenance.py, scripts/pin_images.py, docker-compose.yml entries for guard_nginx,
signer_nginx, docker-proxy, tests/unit/test_provenance.py, tests/scenarios/test_01_rogue_container.py):

1. nginx (guard.conf): listen 443 ssl; ssl_verify_client on; ssl_client_certificate ca.crt;
   proxy to guard:8000 on network guard_internal; set X-Client-CN from $ssl_client_s_dn parsed
   to the CN (use a map), X-Real-IP $remote_addr; strip any incoming X-Client-CN header.
   The guard container is attached ONLY to guard_internal. Same for signer.conf in front of
   signer_gateway.
2. docker-proxy: tecnativa/docker-socket-proxy with CONTAINERS=1 and everything else 0,
   /var/run/docker.sock mounted read-only, only reachable from guard_internal.
3. guard/attestor.py: image_for_ip(ip) -> image_id | None via GET /containers/json on the proxy,
   matching NetworkSettings.Networks.*.IPAddress; 10 s cache; on any error return None
   (fail-closed). Note: nginx sees the client's bank_net IP, so the attestor must look up the
   bank_net address — document this.
4. guard/provenance.py: trusted(cn, ip, op_type, policy, lock, attestor) -> Result(ok, reasons):
   UNTRUSTED_SOURCE if cn unknown, image unknown or not pinned for that cn, or attestor returns
   None; OP_NOT_ALLOWED if op_type not in allowed_ops. Pure logic, attestor injected.
5. scripts/pin_images.py: after `docker compose build`, writes guard/trusted_images.lock.json
   {service_id: [image_id]} for bank services only; never includes the rogue image; prints a diff
   versus the previous lock.
6. Add PROVENANCE_IMAGE_CHECK=off support for unit tests only (refuse if ENV=production).

Tests: unit tests with a fake attestor for every branch; scenario 01 (integration): rogue container
with the stolen payments_svc cert calls the guard -> first request BLOCK with UNTRUSTED_SOURCE;
request without client cert rejected by nginx (HTTP 400); stopping docker-proxy -> BLOCK.

Verify: make setup && python scripts/pin_images.py && pytest tests/unit/test_provenance.py
        pytest -m "integration and scenario" -k 01
```

---

### P2-D · SEC-1 · Signing Gateway (Guarded Mode)

**Branch:** `sec1/signer-guarded`. **Depends on:** P2-C, P0-D, and signing token from P2-E.

```text
Task (SEC-1, files you own: bank/signer_gateway.py, tests/integration/test_signer_guarded.py,
tests/scenarios/test_11_fail_closed.py):

Add SIGNER_MODE=guarded to signer_gateway per docs/SPEC.md §5.2:
- authorize_caller(request): require header X-Client-CN == "guard" (set by signer_nginx) AND a
  header X-Guard-Token containing a token verifiable with the guard public key from
  infra/keys/registry.json (bank/common/signing.verify_token). Token fields must match the request
  body (payment_id, amount_jod, channel) and decision == "ALLOW"; exp <= 30 s; nonce stored in
  Redis SET NX with 60 s TTL to block replay.
- Any failure -> 403 with a reason code, and log it.
- signer only reachable through signer_nginx.

Tests: valid token signs; wrong CN, missing token, expired token, replayed nonce, amount mismatch
-> 403. Scenario 11: stop the guard container, run payments submit and the attack replay ->
zero new ledger rows.

Verify: pytest -m integration tests/integration/test_signer_guarded.py tests/scenarios/test_11_fail_closed.py
```

---

### P2-E · SEC-4 (Thaer) · Guard API and Decision Logic

**Branch:** `sec4/guard-api`. **Depends on:** P2-B, `provenance.py` from P2-C, P1-D, P1-E, and P0-H.

```text
Task (SEC-4, files you own: guard/api.py, guard/decision.py, guard/reasons.py, guard/token.py,
guard/Dockerfile, docker-compose.yml entry for guard, tests/unit/test_decision.py,
tests/unit/test_reasons.py, tests/integration/test_guard_flow.py):

1. guard/decision.py: authorize(req, ctx, deps) exactly in the order of docs/SPEC.md §5.8:
   provenance -> state machine -> idempotency -> circuit breaker -> sensitive ops (call
   deps.sensitive_ops.check if available, else no-op) -> anomaly.score. Decisions ALLOW, HOLD,
   BLOCK, FREEZE. Wrap the whole thing so any exception -> BLOCK with GUARD_ERROR. Always call
   audit_log.append BEFORE returning. Measure latency_ms.
   On ALLOW: emit SIGN_REQUESTED (signed with the guard key), mint the signer token
   (guard/token.py), call signer via signer_nginx with the guard client cert, return its result.
   On HOLD: insert into review_queue.
2. guard/api.py: FastAPI app. POST /authorize (reads X-Client-CN and X-Real-IP set by nginx;
   rejects if absent), GET /health (redis, postgres, policy loaded, model state from
   guard.anomaly.MODEL_DEGRADED), GET /decisions?since= for the dashboard.
   Startup: load_policy (refuse to start on error), load registry and lock file.
3. guard/reasons.py: every reason code from docs/CONTRACTS.md with Arabic and English text, and
   a helper to(codes) -> (ar_list, en_list). Test that every code used anywhere in guard/ exists here.
4. Dockerfile: non-root user, no signing keys of the bank mounted, only the guard key/cert.

Tests: unit tests for decision ordering with fakes (e.g. untrusted source short-circuits before
state machine; exception -> BLOCK; audit written for every outcome). Integration: normal payment
through the guard in guarded mode settles; payment without approval -> BLOCK with reason.

Verify: pytest tests/unit/test_decision.py tests/unit/test_reasons.py
        SIGNER_MODE=guarded make up && pytest -m integration tests/integration/test_guard_flow.py
        make guarded  (replay must be blocked on the first request)
```

---

### P2-F · SEC-3 · Sensitive Operations, Review Queue, and Circuit Breaker Routes

**Branch:** `sec3/sensitive-review`. **Depends on:** P2-E.

```text
Task (SEC-3, files you own: guard/sensitive_ops.py, guard/review.py, guard/api_review.py
(router mounted by api.py — ask SEC-4 to add one include_router line), tests/unit/test_sensitive_ops.py,
tests/integration/test_review.py, tests/scenarios/test_08_sensitive.py):

1. sensitive_ops.check(req, history, policy, now) -> list[reason codes]: SENSITIVE_OP,
   NEW_OP_TYPE (op_type never used by this service in history store), NEW_BENEFICIARY_LARGE,
   OFF_HOURS_LARGE (Asia/Amman business hours from policy). Pure function; history store
   interface injected (Redis set "ops_seen:<service_id>", beneficiary first_seen from Postgres).
2. review.py + api_review.py: GET /review (pending), POST /review/{id} {reviewer_id, action}.
   Reviewer must be role reviewer, not the maker and not any checker of that payment; sensitive
   items need two distinct reviewers; on approval call decision's "forward to signer" function;
   every action appended to the audit log with decision REVIEW.
3. POST /breaker/reset and GET /breaker in the same router using circuit_breaker.reset.

Tests: each sensitive rule; reviewer constraints; scenario 08 grant_permission and change_limit ->
HOLD, never ALLOW or BLOCK; approved by two reviewers -> settles.

Verify: pytest tests/unit/test_sensitive_ops.py && pytest -m integration tests/integration/test_review.py tests/scenarios/test_08_sensitive.py
```

---

### P2-G · AI-2 · Train Markov on Real Simulated Data

**Branch:** `ai2/markov-real`. **Depends on:** P1-F (simulated data).

```text
Task (AI-2, files you own: guard/anomaly/markov.py, guard/anomaly/train_markov.py,
results/markov_eval.md, tests/unit/test_markov.py):

1. train_markov.py --data data/sim --train 1-12 --calib 13 --out guard/anomaly/models:
   builds TokenContext (known maker/checker pairs and known beneficiaries) from days 1–12 only,
   fits MarkovModel per service, saves models/markov.joblib and models/token_context.joblib.
2. On day_13 compute the score distribution and write results/markov_eval.md with: percentiles
   (50, 90, 99, 99.5, 99.9), hold rate at thresholds 0.95/0.99/0.995, top 10 most anomalous
   normal chains with their top_factors (to sanity-check false positives).
3. Make the collusion pattern detectable: generate 50 collusion chains (new pair, 02:30 Amman,
   new beneficiaries) with the same generator utilities and report their detection rate at each
   threshold.
4. Performance: vectorize transition lookups (dict of arrays), keep score() < 2 ms.

Verify: python guard/anomaly/train_markov.py --data data/sim && pytest tests/unit/test_markov.py
```

---

### P2-H · AI-3 · Train Isolation Forest and Generate `baselines.json`

**Branch:** `ai3/iforest-real`. **Depends on:** P1-F (simulated data).

```text
Task (AI-3, files you own: guard/anomaly/iforest.py, guard/anomaly/baselines.py,
guard/anomaly/train_iforest.py, tests/unit/test_baselines.py):

1. train_iforest.py --data data/sim --train 1-12 --out guard/anomaly/models: per-minute features
   per service from days 1–12, fit IForestModel, save models/iforest.joblib and the training
   p99 per feature (for top_factors).
2. baselines.py: compute baselines.json exactly per the JSON Schema in docs/CONTRACTS.md from
   days 1–12: per channel and global, per Amman hour 0–23, 60 s windows: count_mean, count_std,
   sum_mean, sum_std (business days only; include zero-activity minutes in the statistics).
   Validate the output against the schema before writing guard/anomaly/models/baselines.json.
3. Notify SEC-3 (in your summary) when baselines.json is ready, with the path and an example
   threshold for swift at 10:00 = sum_mean + 4*sum_std.

Tests: schema validation; zero-activity hours handled; baselines deterministic.

Verify: python guard/anomaly/train_iforest.py --data data/sim && python -m guard.anomaly.baselines --data data/sim
        pytest tests/unit/test_baselines.py
```

---

### P2-J · AI-1 · Monitoring Dashboard Skeleton

**Branch:** `ai1/dashboard`. **Depends on:** P1-A, P1-C, and `/decisions` from P2-E when merged.

```text
Task (AI-1, files you own: dashboard/app.py, dashboard/components/*.py, dashboard/Dockerfile,
docker-compose.yml entry for dashboard):

Build a Streamlit dashboard in Arabic, right-to-left (inject CSS: direction: rtl; text-align:
right; use a font that supports Arabic such as "Noto Kufi Arabic" bundled locally — no internet at
runtime). Auto-refresh every 1 s (streamlit autorefresh via st.rerun with a timer, no external
component that needs internet).
Version 1 (this task):
- Mode banner: unguarded mode (red) or guarded mode (green) from env SIGNER_MODE.
- Big counters: Amount Stolen (signer /stats loss_jod), Amount Protected
  (sum of amounts in BLOCK/FREEZE decisions), and Total Operations.
- Live table of the last 50 decisions from guard GET /decisions (time, service, channel, amount,
  decision colored ALLOW green / HOLD amber / BLOCK red / FREEZE dark red, Arabic reason).
  If the guard is not running (legacy mode), show the last 50 ledger rows instead.
Read-only DB access with the dashboard_ro role. Format amounts as JOD with thousands separators.

Verify: make up && open http://localhost:8501 while normal_day.py runs; take a screenshot to
docs/figures/dashboard_v1.png.
```

---

# Phase 3: AI Integration

**Time:** Nov 22, 14:00 to 23:00. **Gate:** G3.

---

### P3-A · AI-2 · Final Markov Delivery

**Branch:** `ai2/markov-final`. **Depends on:** P2-G.

```text
Task (AI-2, files you own: guard/anomaly/markov.py, guard/anomaly/tokens.py,
tests/scenarios/test_09_collusion.py (shared with AI-3: you write the Markov-level assertions)):

Finalize the Markov model for integration:
1. Provide a function markov_score_for_request(req, history, ctx) -> (score, factors) that builds
   the chain from history (events of this payment) and scores it. This is what combined.py calls.
2. Freeze the token vocabulary and Arabic factor dictionary; add any missing translations so no
   factor ever falls back to raw tokens (test this over all day_13 chains).
3. Write the Markov part of scenario 09: two employees who never worked together, valid approvals
   at 02:30 Amman time to new beneficiaries — Markov score must exceed the calibrated threshold
   for all 5 payments.
4. Load time of the model < 1 s; score < 2 ms p95 (add a benchmark test).

Verify: pytest tests/unit/test_markov.py tests/scenarios/test_09_collusion.py -m "not integration"
```

---

### P3-B · AI-3 · Combined Model, Threshold Calibration, and Guard Wiring

**Branch:** `ai3/combined`. **Depends on:** P3-A, P2-H.

```text
Task (AI-3, files you own: guard/anomaly/combined.py, guard/anomaly/train.py,
guard/anomaly/__init__.py, Makefile target "train" (ask SEC-4 to approve the Makefile change),
models/thresholds.json):

1. combined.py: load markov + token context + iforest + thresholds; score(req, history) ->
   AnomalyResult with score = max(markov_pct, iforest_pct), is_anomalous if either exceeds its own
   threshold, top_factors merged (max 3, deduplicated), model="combined". Feeds the live feature
   window via features.record_event for each authorize call.
2. train.py: one entry point running offline_generator (if data missing) -> train_markov ->
   train_iforest -> baselines -> threshold calibration on day_13 so that the share of PAYMENTS
   held because of the model is <= 0.4%. Write models/thresholds.json
   {"markov": t1, "iforest": t2, "calibrated_on": "day_13", "target_hold_rate": 0.004,
   "achieved_hold_rate": x}.
3. Make ANOMALY_BACKEND=combined the default in docker-compose for the guard, with the models
   directory mounted read-only. Keep the stub fallback behavior.
4. Run the full guard with normal_day.py for 5 minutes and confirm /authorize p95 latency is
   still < 50 ms; if not, profile and optimize (cache feature windows, avoid pandas in the hot path).

Verify: make train && ANOMALY_BACKEND=combined make up && python simulator/normal_day.py --rate 10 --duration 300
        check GET /health shows model loaded and not degraded
```

---

### P3-C · AI-3 · Evaluation and Scenarios 6, 9, and 10

**Branch:** `ai3/eval`. **Depends on:** P3-B, P3-E.

```text
Task (AI-3, files you own: guard/anomaly/evaluate.py, results/ai_eval.md,
tests/scenarios/test_06_smurfing.py, tests/scenarios/test_09_collusion.py (integration part),
tests/scenarios/test_10_normal_day.py):

1. evaluate.py writes results/ai_eval.md: false-positive rate on held-out day_14 (payments held
   because of the model / total), detection for scenario 6 and 9 data from simulator/attacks/
   scenarios.py, score distributions (PNG to docs/figures/), model latency p50/p95.
   Every number must be computed by the script — nothing typed manually.
2. Scenario 06 (integration): smurfing burst through the real guard -> HOLD within the first
   60 s and FREEZE afterwards (breaker + model).
3. Scenario 09 (integration): collusion payments through the real guard -> HOLD with
   UNUSUAL_SEQUENCE and an Arabic factor.
4. Scenario 10: replay day_14 through the decision logic (direct call with real models, breaker
   with fakeredis and simulated clock) -> holds < 0.5% and zero BLOCK/FREEZE.

Verify: python -m guard.anomaly.evaluate && pytest -m scenario -k "06 or 09 or 10"
```

---

### P3-D · SEC-3 · Dynamic Breaker Thresholds and Scenario 7

**Branch:** `sec3/dynamic-breaker`. **Depends on:** P2-H (`baselines.json`).

```text
Task (SEC-3, files you own: guard/circuit_breaker.py, tests/unit/test_circuit_breaker.py,
tests/scenarios/test_07_multichannel.py):

1. Implement a BaselineThresholds provider reading guard/anomaly/models/baselines.json:
   threshold = min(static cap from policy, mean + k*std for the current Amman hour), k from
   policy dynamic_k_std; fall back to static when the hour is missing or the file is absent.
   Support GUARD_HOUR_OVERRIDE for the live demo.
2. Make the multi-channel rule use dynamic thresholds per channel.
3. Expose breaker state for the dashboard: GET /breaker returns level per channel + global,
   tripped_at, reasons.
4. Scenario 07 (integration): the attack replay on swift+rtgs+cliq through an APPROVED source
   (bypass provenance by using a pinned test image so we test the breaker alone) ->
   GLOBAL_FROZEN within <= 5 s of the first breach; all further requests FREEZE; reset needs two
   operators.

Verify: pytest tests/unit/test_circuit_breaker.py && pytest -m "integration and scenario" -k 07
```

---

### P3-E · AI-1 · Attack Scenario Data for 6 and 9

**Branch:** `ai1/scenario-data`. **Depends on:** P1-F.

```text
Task (AI-1, files you own: simulator/attacks/scenarios.py, tests/unit/test_scenario_generators.py):

Implement generators used by both offline evaluation and live integration tests:
- smurfing(seed, n_accounts=300, amount_range=(800,1500), minutes=3) -> list of payment specs
  each with a FULL valid approval chain (this attack has valid approvals; only volume is abnormal).
- collusion(seed, n=5) -> payments by a maker/checker pair never seen together in data/seed,
  at 02:30 Asia/Amman, to new beneficiaries, amounts 30,000–45,000 (under dual approval).
- For each: an offline mode returning Events (for evaluate.py) and a live mode that drives the
  real bank services (create/approve/check-limits/submit) with asyncio + httpx.
- grant_permission / change_limit request builders for scenario 08.

Tests: chains valid per state machine rules; collusion pair is not in maker_checker_pairs.json;
deterministic with seed.

Verify: pytest tests/unit/test_scenario_generators.py
```

---

### P3-F · SEC-4 (Thaer) · Integration Review

**Branch:** `sec4/integration`. **Depends on:** P3-B, P3-D.

```text
Task (SEC-4, review + glue only; files you own: guard/decision.py, guard/api.py, Makefile,
docker-compose.yml):

1. Review the diff of guard/anomaly/ and guard/circuit_breaker.py merged today against
   docs/SPEC.md §5.5, §5.7, §5.8 and docs/CONTRACTS.md. Report deviations as a checklist.
2. Ensure decision.py passes the right `history` to anomaly.score and calls
   features.record_event; ensure the model can only ADD reasons (never BLOCK).
3. Run the whole test suite: make test && make test-int. Fix glue issues in your files; for bugs in
   other owners' files, write precise issue descriptions (file, function, failing test, expected).
4. Confirm gate G3 from docs/BUILD_SEQUENCE.md and write the result to docs/GATES.md
   (date, gate, each criterion PASS/FAIL with the command used).

Verify: make test && make test-int
```

---

# Phase 4: Full Verification and Metrics

**Time:** Nov 23. **Gate:** G4.

---

### P4-A · SEC-4 (Thaer) · Guarded Attack Run and Final Report

**Branch:** `sec4/report`. **Depends on:** G3.

```text
Task (SEC-4, files you own: scripts/run_guarded.py, scripts/report.py, scripts/run_all_scenarios.py,
results/*):

1. run_guarded.py: same seed and parameters as run_baseline.py but SIGNER_MODE=guarded; writes
   results/guarded.json {loss_jod, protected_jod, attack_requests, first_malicious_at,
   first_block_or_freeze_at, detection_seconds, decisions_by_type}.
2. run_all_scenarios.py: runs pytest -m scenario with junit XML to results/scenarios.xml.
3. report.py builds results/metrics.md (Arabic headings) with:
   - Table of 12 scenarios: #, scenario, control, expected, actual, PASS/FAIL (from the XML).
   - The 4 metrics: loss vs baseline (% of baseline), detection time, false positives
     (from results/ai_eval.md data, not retyped), p95 latency (from results/bench.json).
   - Comparison line with Binance: 20:05 -> ~22:30 UTC manual stop vs our detection_seconds.
   - Honest notes: simulated data; any missed target stated plainly.

Verify: make baseline && make guarded && python scripts/run_all_scenarios.py && python scripts/report.py
```

---

### P4-B · SEC-4 (Thaer) · Red Team Attempts

**Branch:** `sec4/red-team`. **Depends on:** G3.

```text
Task (SEC-4, files you own: tests/redteam/*.py, docs/RED_TEAM.md):

Write one automated test per attack attempt against the running stack, then document results in
docs/RED_TEAM.md (attempt | expected | result | fix/owner):
1. Call guard:8000 directly from bank_net bypassing nginx with a forged X-Client-CN header
   (must be unreachable — network isolation).
2. Send X-Client-CN through nginx without a client cert (nginx must reject) and with a cert from
   a different self-made CA.
3. Replay a captured guard->signer token; use an expired token; modify amount after signing.
4. Event signed by limits_svc claiming type APPROVED; event with valid signature but altered
   payment_id.
5. Split a 600,000 JOD transfer into 600 x 1,000 JOD with valid approvals.
6. Hammer /authorize while restarting the guard container: no ALLOW may be issued without an
   audit row; signer must reject during downtime.
7. Try to edit guard/policies.yaml inside the running container (read-only filesystem expected).
For any successful bypass, open an issue for the owner with reproduction steps.

Verify: pytest tests/redteam -m integration
```

---

### P4-C · SEC-3 · Load Benchmarking with Locust

**Branch:** `sec3/bench`. **Depends on:** G3.

```text
Task (SEC-3, files you own: tests/load/locustfile.py, scripts/bench.py, Makefile target bench
(coordinate with SEC-4)):

1. locustfile.py: users that pre-build fully approved payment chains (via the bank services) and
   then call /authorize through nginx with mTLS client certs; separate task measuring only
   the /authorize request.
2. scripts/bench.py: runs locust headless (e.g. 50 users, spawn 10/s, 2 minutes), parses the
   stats CSV, writes results/bench.json {p50_ms, p95_ms, p99_ms, rps, errors} for /authorize only.
3. If p95 >= 50 ms: profile (py-spy or cProfile) and write findings to docs/PERF.md with the
   top 3 hotspots and owners.

Verify: make bench && cat results/bench.json
```

---

### P4-D · AI-1 · Complete Monitoring Dashboard

**Branch:** `ai1/dashboard-final`. **Depends on:** P2-J, P2-F, P3-D.

```text
Task (AI-1, files you own: dashboard/*):

Complete the dashboard for the live demo:
- Circuit breaker panel: per channel + global level with colors and the Arabic reason; two-person
  reset form (operator id 1, operator id 2) calling POST /breaker/reset twice.
- Review queue: pending HOLDs with reasons; approve/reject with reviewer id.
- Audit panel: head hash, row count, button "Verify audit integrity" running the verify logic
  (call scripts/verify_audit.py as a module) and showing OK or the broken row.
- Live loss chart over time (loss_jod per second) — this is the key visual of the demo:
  in legacy mode it climbs steeply; in guarded mode it stays flat.
- Decision rate chart by type.
- "Demo controls" sidebar hidden behind env DEMO_CONTROLS=1: buttons to start normal traffic,
  start the attack, toggle mode (these call make targets via subprocess).
Everything must work offline. Test at 1280x720 (projector resolution).

Verify: run make demo-dry (or manually: normal traffic + attack in both modes) and save
screenshots docs/figures/dashboard_legacy.png and dashboard_guarded.png.
```

---

### P4-E · AI-3 · Numbers Consistency Check

**Branch:** `ai3/numbers`. **Depends on:** P4-A.

```text
Task (AI-3, files you own: guard/anomaly/evaluate.py, tests/unit/test_numbers_consistency.py):

Add a test that parses results/ai_eval.md and results/metrics.md and asserts the false-positive
rate, detection rates and model latency are identical in both (same source data). If they differ,
fix evaluate.py so metrics.md reads its values from a machine-readable results/ai_eval.json
instead of the markdown. Regenerate everything with make train && python -m guard.anomaly.evaluate.

Verify: pytest tests/unit/test_numbers_consistency.py
```

---

### P4-F · SEC-1 and SEC-2 · Documentation

**Branch:** `sec1/docs` or `sec2/docs`. **Depends on:** G3.

```text
Task (SEC-1 writes docs/ARCHITECTURE.md and the provenance/mTLS parts of docs/DECISIONS.md;
SEC-2 writes the state machine, signing and policy parts of docs/DECISIONS.md and the
"How to change policy" section of README.md):

- docs/ARCHITECTURE.md: Mermaid diagram of services, networks (bank_net, guard_internal), nginx,
  docker-proxy, guard, signer; the red attack path of the rogue container; a sequence diagram of a
  normal payment and of the blocked attack; trust boundaries; what is fail-closed and why.
- docs/DECISIONS.md: one entry per decision (context, decision, alternatives, consequences):
  attestor-based image check instead of self-reported digest; nginx mTLS termination; Redis Streams
  instead of Kafka; model can only HOLD; canonical JSON; per-payment streams.
- README "How to change policy": edit guard/policies.yaml, restart guard, two-person rule,
  examples (raise SWIFT limit, add a sensitive op).
- README "Limitations" from docs/SPEC.md §11.
Keep Arabic first, then English.

Verify: render Mermaid locally (mermaid-cli if installed) or check on GitHub preview.
```

---

### P4-G · AI-2 · Clean-Machine Offline Run

**Branch:** `ai2/clean-run`. **Depends on:** G3.

```text
Task (AI-2, files you own: scripts/clean_run.sh, docs/OFFLINE.md, Makefile target prefetch
(coordinate with SEC-4)):

1. make prefetch: pulls/builds every image and pip wheels into a local cache so the demo laptop
   needs no internet.
2. scripts/clean_run.sh: from a fresh clone: make setup, make train, make up, make test,
   make test-int, make baseline, make guarded, make report; records wall time of each step and
   fails loudly with the step name.
3. Run it with networking disabled after prefetch (docker network disconnect or OS airplane mode)
   and document every problem and fix in docs/OFFLINE.md.

Verify: bash scripts/clean_run.sh   -> all steps PASS, total time recorded
```

---

# Phase 5: Presentation

**Time:** Nov 24.

---

### P5-A · SEC-4 (Thaer) · Demo Script and `make demo`

**Branch:** `sec4/demo`. **Depends on:** G4.

```text
Task (SEC-4, files you own: scripts/demo.py, docs/DEMO.md, Makefile target demo):

1. scripts/demo.py: an interactive, step-by-step runner for the 3-minute live demo; each step waits
   for Enter and prints in Arabic what the presenter should say:
   step 1: reset state (clean ledger/audit/breaker), start normal traffic, open dashboard;
   step 2: legacy mode, launch the Binance replay for 45 s — loss counter climbs;
   step 3: stop, switch to guarded mode, relaunch the identical replay — first request BLOCK
           with "untrusted source", then multi-channel FREEZE, loss stays ~0;
   step 4: show audit chain verify OK, then show the scenario/metrics table from results/metrics.md.
   Each step must be idempotent and finish in < 10 s of setup time. Ctrl-C safely stops everything.
2. docs/DEMO.md: the exact script (who speaks, what to click, what number appears), timings,
   recovery steps if something fails (switch to backup video at docs/demo.mp4),
   and the expected judge questions with answers from docs/SPEC.md.

Verify: run make demo end to end twice, timing each step.
```

---

### P5-B · AI-1 · Backup Video Recording

**Branch:** `ai1/video`. **Depends on:** P5-A.

```text
Task (AI-1, files you own: scripts/record_demo.md, docs/demo.mp4 (git LFS or external link)):

Write a short checklist for recording the backup video with OBS or the OS screen recorder:
resolution 1280x720, dashboard full screen on one side and terminal on the other, Arabic
captions for each step, total <= 3 minutes, exported MP4 H.264. Then record it following
docs/DEMO.md, and add the file (or a link) to docs/.
```

---

## Final Notes

- **Execution order per member:** Execute your prompts in order from the table at the top. Do not start a prompt until its dependencies are merged to `main`.
- **If the agent leaves your owned files:** Stop it, remind it of Rule 1 in the Fixed Preamble, and ask it to revert the change.
- **If a prompt conflicts with `SPEC.md`:** `SPEC.md` is the source of truth; record the conflict in `docs/DECISIONS.md`.
- **After every gate:** The team lead records the result in `docs/GATES.md`.
