# Flow Guard: Detailed Task Distribution

Last updated: Nov 21, 2026 · @bmt

This document is each member's reference: what to build, where to write the code, what to receive from others, what to hand over, and when a task is done. The full technical specification is in `flow-guard-claude-code-prompt.md`; if this file conflicts with it, the spec wins.

---

## 0. Ground Rules for Everyone

- **Branches:** Each member works on a feature branch (e.g., `ai/data`, `sec/provenance`) and opens a Pull Request to `main`. No PR merges until `make test` passes and another member reviews it.
- **Code:**
  - Python 3.11 with type hints.
  - Every rule is a small pure function testable without Docker.
  - `ruff` clean before every commit.
- **Determinism:** Any random code accepts `--seed` (default `42`).
- **Secrets:** Keys and certificates never enter git. They are generated into `infra/secrets/`, which is in `.gitignore`.
- **Blockers:** If blocked for more than an hour, post in the team chat with: what the problem is, what you tried, and what you need.
- **Numbers:** Every number shown in slides must come from a re-runnable script under `scripts/`. No hand-typed numbers.

### Schedule

| Date | Deliverable |
| --- | --- |
| Nov 21 (Today) | Shared contracts in Section 1 frozen before noon. Deterministic controls complete. AI team prepares data. |
| Nov 22 | Models trained and integrated into the guard. Binance replay attack blocked from the first request. |
| Nov 23 | All 12 scenarios pass, and all 4 metrics are computed. |
| Nov 24 | Dashboard, three slides, backup demo video, and a full rehearsal. |

---

## 1. Shared Contracts Between Tracks

Frozen on day one; changes require approval from the team lead and the affected owner.

### 1.1 Event Envelope

```json
{
  "event_id": "uuid4",
  "payment_id": "uuid4",
  "type": "CREATED | VALIDATED | APPROVED | LIMIT_CHECKED | SIGN_REQUESTED | SIGNED | SETTLED",
  "service_id": "payments_svc",
  "actor_id": "emp-0142",
  "op_type": "outgoing_transfer",
  "channel": "swift | rtgs | cliq | payroll",
  "amount_jod": "12500.000",
  "beneficiary_id": "ben-00031",
  "account_id": "acc-01022",
  "ts": "2026-11-17T10:21:04.123Z",
  "payload": {},
  "sig": "base64"
}
```

- Amounts are 3-decimal strings because the Jordanian Dinar (JOD) divides into 1,000 fils.
- Timestamps are UTC ISO-8601.
- Canonical JSON is serialized as:

```python
json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
```

### 1.2 Training Data Format (AI Team → Everyone)

- **Path:** `data/sim/day_XX.parquet`, from `day_01` to `day_14`. Day 14 is held out for testing and never used in training.
- **Columns:** Same fields as the event envelope without `sig`, plus `is_attack` (bool), which is always `false` on normal days.
- **Metadata file** `data/sim/meta.json` contains:
  - The random `seed` used.
  - Payment count per day.
  - List of employees and their roles.

### 1.3 `baselines.json` (AI Team → Circuit Breaker)

```json
{
  "version": 1,
  "generated_at": "2026-11-22T10:00:00Z",
  "window_seconds": 60,
  "per_channel": {
    "swift": {
      "0":  {"count_mean": 0.1, "count_std": 0.3, "sum_mean": 1200.0, "sum_std": 5000.0},
      "...": {},
      "23": {}
    }
  },
  "global": { "0": {}, "...": {}, "23": {} }
}
```

- Keys `"0"` through `"23"` are hours of the day in Amman local time.
- If an hour has no data, the breaker falls back to the static limit in `policies.yaml`.

### 1.4 Model Interface (AI Team → Guard Logic)

```python
# guard/anomaly/__init__.py
@dataclass
class AnomalyResult:
    score: float  # 0..1, higher means more unusual
    is_anomalous: bool  # score >= threshold
    top_factors: list[str]  # human-readable Arabic reasons, max 3
    model: str  # "markov" | "iforest" | "combined"


def score(req: AuthorizeRequest, history: list[Event]) -> AnomalyResult: ...
```

- **Latency:** Must execute in under 10 ms.
- **On failure:** If it raises an exception, the guard treats it as "unknown" and appends `UNUSUAL_SEQUENCE` (holds the request, never blocks).
- **Until ready:** `guard/anomaly/stub.py` always returns `is_anomalous=False`. Security tracks develop against it from day one.

### 1.5 Reason Codes

- Every new reason code must be added to `guard/reasons.py` with both Arabic and English text in the same PR.
- An automated test verifies no code is missing text.

---

## 2. AI Team

### AI-1: Data and Simulation

**Goal:** A mock bank that behaves like a real one. Simulation data is what the model learns from; if it isn't realistic, the demo won't be convincing.

**Files:** `simulator/offline_generator.py`, `simulator/normal_day.py`, `simulator/seed_data.py`, `simulator/attacks/scenarios.py` (Scenarios 6 and 9 only).

**Tasks in order:**

1. **Seed data** (`seed_data.py`), written to Postgres and `data/seed/*.json`:
   - 2,000 accounts, each with type (individual or corporate) and daily limit.
   - 5,000 beneficiaries with Jordanian IBAN format `JO\d{2}[A-Z]{4}\d{22}`.
   - 60 employees: 30 makers, 25 checkers, and 5 reviewers.
   - Each maker normally pairs with 2 or 3 regular checkers (critical for Scenario 9).
   - 20 beneficiaries marked `is_attacker=true` (used solely for loss accounting).

2. **Day generator** (`offline_generator.py --days 14 --seed 42`):
   - Business days are Sunday–Thursday. Friday and Saturday run at ~2% of normal volume.
   - Intraday traffic curve:
     - Peak between 09:00 and 12:00.
     - Lull between 13:00 and 14:00.
     - Tapering after 16:00.
     - Near zero overnight.
   - Amounts sampled from log-normal distributions per channel:

     | Channel | Median | Max Limit | Traffic Share |
     | --- | --- | --- | --- |
     | CliQ | ~80 JOD | 5,000 | 70% |
     | RTGS | ~15,000 JOD | 500,000 | 20% |
     | SWIFT | ~40,000 JOD | 2,000,000 | 10% |

   - Payroll runs as a large batch on the last business day of the month, between 10:00 and 11:00, via `payroll_svc`.
   - 5,000 to 20,000 payments per day.
   - Each payment generates its full event chain with realistic delays: approval 2–40 minutes after creation; signing 5–120 seconds after limit check.
   - Payments above 50,000 JOD receive dual approval from two distinct checkers.
   - 3% of beneficiaries each day are new beneficiaries.

3. **Live traffic** (`normal_day.py --rate 10 --duration 600`):
   - Sends live payments through the real services using the same distributions, populating the dashboard during the demo.

4. **Scenario 6 data:** 300 distinct accounts, each withdrawing 800–1,500 JOD (below every individual limit) within 3 minutes.

5. **Scenario 9 data:**
   - A maker and checker who have never worked together before.
   - Structurally valid approvals at 02:30 AM.
   - 5 consecutive transfers to new beneficiaries.

**Receives:** Event envelope (Section 1.1) and service URLs from the mock bank team.

**Delivers:** `data/sim/day_01..14.parquet` and `meta.json` **before the end of Nov 21**. The rest of the AI team is blocked on this.

**Acceptance criteria:**
- [ ] `python simulator/offline_generator.py --days 14 --seed 42` finishes in under 5 minutes and is deterministic.
- [ ] A simple plot (notebook or PNG under `docs/figures/`) showing traffic by hour and amount distribution per channel.
- [ ] Zero normal-day payments violate maker/checker separation or state ordering, verified by `tests/unit/test_generator.py`.
- [ ] `normal_day.py` runs for 10 minutes against the mock bank with no errors.

---

### AI-2: Sequence Model (Markov)

**Goal:** Catches unusual *methods* even when every individual step is valid. This model is the only defense against colluding employees (Scenario 9).

**Files:** `guard/anomaly/markov.py`, `guard/anomaly/tokens.py`, `tests/unit/test_markov.py`.

**Tasks in order:**

1. **Event tokenization** (`tokens.py`): each event becomes a token combining type and context, e.g., `APPROVED|swift|hour=night`. Additional context tokens:
   - **Hour bucket:** `work` (08:00–16:00), `evening` (16:00–22:00), `night` (otherwise).
   - **Amount bucket:** `S` (< 1,000), `M` (up to 50,000), `L` (> 50,000).
   - **Maker/checker relationship:** `pair=known` if seen together in training, else `pair=new`.
   - **Beneficiary:** `ben=new` or `ben=known`.

2. **Training:**
   - Transition matrix per service from `day_01` through `day_12`.
   - Laplace smoothing (`alpha=1`) so no probability is zero.
   - Saved to `models/markov.joblib`.

3. **Scoring:**
   - Raw score = mean negative log-likelihood of transitions in the payment chain.
   - Mapped to `[0, 1]` using the training score distribution (percentile rank).

4. **Human-readable factors:**
   - The two rarest transitions become readable Arabic strings (e.g., nighttime approval from a never-before-seen employee pair).
   - Placed in `top_factors`.

5. **Measurement** on `day_13`:
   - Score distribution.
   - Fraction of payments exceeding candidate thresholds `0.95`, `0.99`, and `0.995`.

**Receives:** Data from AI-1. Can start earlier with 200 hand-crafted payments to build code and tests.

**Delivers:**
- `markov.py` exposing `fit(events)` and `score(chain) -> (float, list[str])`.
- `models/markov.joblib`.

**Acceptance criteria:**
- [ ] Normal payments from `day_14` score below threshold in ≥ 99.5% of cases.
- [ ] All Scenario 9 payments score above threshold.
- [ ] Single-payment `score` latency < 2 ms.
- [ ] All `top_factors` are clear Arabic text with no raw internal tokens like `pair=new`.

---

### AI-3: Isolation Forest, Training, and Evaluation

**Goal:** Catches unusual *volume* and *rhythm* (e.g., bursts of small operations) and turns the whole team's work into honest, reproducible numbers for the demo.

**Files:** `guard/anomaly/features.py`, `iforest.py`, `combined.py`, `train.py`, `evaluate.py`, and `guard/anomaly/__init__.py` (interface from Section 1.4).

**Tasks in order:**

1. **Features** (`features.py`): per service per minute:
   - Operation count.
   - Sum of amounts.
   - Mean amount.
   - Distinct beneficiaries.
   - New beneficiaries.
   - New operation types on this service.
   - Distinct channels.
   - Distinct employees.
   - Hour: `sin` and `cos` of hour of day.
   - Is business day flag.

   The exact same code must run both offline on parquet files during training and live on Redis windows inside the guard.

2. **Isolation Forest** (`iforest.py`):
   - `n_estimators=200`, `contamination="auto"`, `random_state=42`.
   - Trained on `day_01` through `day_12`.

3. **Combination** (`combined.py`):
   - Final score = `max(markov, iforest)`.
   - `is_anomalous` is true if either model exceeds its threshold.
   - Combines `top_factors` from both models.

4. **Threshold tuning** (`train.py`):
   - On `day_13`, choose thresholds so the model hold rate stays ≤ 0.4%, leaving headroom for rule-based holds under the 0.5% ceiling.
   - Write thresholds to `models/thresholds.json`.

5. **`baselines.json`:** Computed from `day_01` through `day_12` per Section 1.3 and handed to the containment track.

6. **Evaluation** (`evaluate.py`): writes `results/ai_eval.md` containing:
   - False positive rate on `day_14`.
   - Detection rate on Scenarios 6 and 9.
   - Score distributions.
   - Execution latency.

7. **One-command pipeline:** `make train` runs generator → training → evaluation in order.

8. **Tests:** `tests/scenarios/test_06_smurfing.py`, `test_09_collusion.py`, and `test_10_normal_day.py`.

**Receives:** Data from AI-1 and `markov.py` from AI-2.

**Delivers:** `models/*.joblib`, `thresholds.json`, `baselines.json`, `results/ai_eval.md`, and live `anomaly.score` ready to replace `stub.py`.

**Acceptance criteria:**
- [ ] `make train` runs from scratch in under 10 minutes.
- [ ] False positive rate on `day_14` < 0.5%.
- [ ] Scenario 6 raises risk within the first minute.
- [ ] Full `anomaly.score` p95 latency < 10 ms.
- [ ] Numbers in `ai_eval.md` match what appears on slides.

---

## 3. Cybersecurity Team

### SEC-1: Provenance and Identity

**Goal:** This control alone stops the Binance-style attack (Scenario 1). A rogue container presenting a valid stolen certificate must be rejected because its image digest is untrusted.

**Files:** `infra/certs/gen_certs.sh`, `infra/nginx/*.conf`, `guard/attestor.py`, `guard/provenance.py`, `scripts/pin_images.py`.

**Tasks in order:**

1. **Certificates** (`gen_certs.sh`):
   - Local CA.
   - One certificate per service with `CN = service_id`: `payments_svc`, `approvals_svc`, `limits_svc`, `payroll_svc`, `guard`, `signer_gateway`.
   - Output to `infra/secrets/certs/`; each service mounts only its own files.

2. **nginx in front of guard:**
   - `ssl_verify_client on`, `ssl_client_certificate` pointing to `ca.crt`.
   - Forwards `X-Client-CN` and `X-Real-IP`.
   - Guard is reachable only from `guard_internal`.
   - **Test:** request without a client cert is rejected by nginx itself.

3. **nginx in front of signer gateway:** Same setup. In `guarded` mode only `CN=guard` is accepted.

4. **Attestor** (`attestor.py`):
   - Queries `docker-socket-proxy` with read-only container permissions (`CONTAINERS=1`), calling `GET /containers/json`.
   - Maps caller IP to container and extracts `ImageID`.
   - Caches results for 10 seconds.
   - If Docker does not respond, treats the source as untrusted (fail-closed).

5. **Image pinning** (`pin_images.py`):
   - Runs after `docker compose build`.
   - Writes `guard/trusted_images.lock.json` as `{service_id: [image_id]}`.
   - The `rogue` image is never pinned.

6. **Provenance check** (`provenance.py`): `trusted(cn, ip, op_type)` returns true only if all three hold:
   - CN exists in `services`.
   - Image digest is in the lockfile.
   - `op_type` is in `allowed_ops` for that service.

**Acceptance criteria:**
- [ ] `tests/scenarios/test_01_rogue_container.py`: rogue container presents the real `payments_svc` cert and is blocked on its first request with `UNTRUSTED_SOURCE`.
- [ ] `payroll_svc` requesting `outgoing_transfer` is blocked.
- [ ] Stopping `docker-socket-proxy` blocks all requests; nothing is allowed.
- [ ] `docs/DECISIONS.md` explains why the guard inspects container digests independently rather than trusting self-reported claims.

---

### SEC-2: Approval Chain Integrity

**Goal:** No signing without a complete, valid, unforgeable event chain.

**Files:** `infra/keys/gen_keys.py`, `bank/common/signing.py`, `guard/state_machine.py`, `guard/idempotency.py`, `guard/policies.py`.

**Tasks in order:**

1. **Keys** (`gen_keys.py`):
   - Ed25519 keypair per service.
   - Private keys in `infra/secrets/keys/<svc>.pem`.
   - Public keys in `infra/keys/registry.json` (the only file the guard reads).

2. **Signing** (`signing.py`):
   - `sign_event(event, private_key)` and `verify_event(event, registry)` over canonical JSON.
   - **Test:** modifying any character in the event breaks verification.

3. **Policies** (`policies.py`):
   - Pydantic models for `policies.yaml`.
   - Invalid policy prevents the guard from starting.

4. **State machine** (`state_machine.py`): `evaluate(events, policy, now)` returns `ok` and a list of reason codes. Checks:
   - **Every event's signature** → `BAD_EVENT_SIGNATURE`
   - **Authorized emitter per event:** e.g., only `approvals_svc` may emit `APPROVED` → `UNAUTHORIZED_EMITTER`
   - **Strict ordering without skips or duplicates** → `INCOMPLETE_CHAIN`
   - **Maker ≠ checker** → `MAKER_IS_CHECKER`
   - **Two distinct checkers above threshold, neither being maker** → `DUAL_APPROVAL_MISSING`
   - **Step timeouts** → `STEP_TIMEOUT`
   - **Consistency of amount, channel, and beneficiary across all events and the sign request** → `CHAIN_MISMATCH`

5. **Idempotency** (`idempotency.py`):
   - `claim(payment_id)` using `SET authorized:{id} NX EX 86400`.
   - Second request → `DUPLICATE_SIGN_REQUEST`.

**Acceptance criteria:**
- [ ] Unit test per rule: at least one passing and one failing case.
- [ ] Scenarios 2, 3, 4, and 5 pass in `tests/scenarios/`.
- [ ] Changing amount between `APPROVED` and sign request is blocked.
- [ ] `evaluate` latency on a 7-event chain < 5 ms.

---

### SEC-3: Containment and Audit

**Goal:** Even if a malicious operation slips through, loss stays minimal and everything is logged tamper-evidently.

**Files:** `guard/circuit_breaker.py`, `guard/sensitive_ops.py`, `guard/review.py`, `guard/audit_log.py`, `scripts/verify_audit.py`, and `infra/sql/init.sql` (tables owned by this track).

**Tasks in order:**

1. **Circuit breaker:**
   - 60 s and 600 s sliding windows on Redis ZSETs per account, per channel, and global (measuring count and sum).
   - **Effective limit:** minimum of the static YAML limit and `mean + 4 * std` from `baselines.json` (falls back to static limits until `baselines.json` exists).
   - **3+ channels exceeding limits in the same minute** triggers `GLOBAL_FROZEN` with `MULTI_CHANNEL_OUTFLOW`.
   - **State ladder:** `NORMAL` → `HOLD_NEW` → `CHANNEL_FROZEN` → `GLOBAL_FROZEN`.
   - **Reset:** `POST /breaker/reset` requires two distinct operators within 10 minutes, recorded in the audit log.

2. **Sensitive operations:** always held for human review when:
   - Operation type is in `sensitive_ops`.
   - Operation type is new for that service.
   - New beneficiary with amount ≥ 20,000 JOD.
   - Amount ≥ 50,000 JOD outside business hours (Sun–Thu, 08:00–16:00 Amman time).

3. **Review queue:**
   - Table `review_queue` and `POST /review/{id}`.
   - Reviewer cannot be maker or any checker.
   - Sensitive operations require two distinct reviewers.

4. **Audit log:**
   - `hash = sha256(prev_hash + canonical_json(row))`.
   - `pg_advisory_xact_lock` to serialize concurrent writes.
   - Trigger blocking `UPDATE` and `DELETE`.
   - Guard DB role has `INSERT` and `SELECT` only.

5. **`verify_audit.py`:**
   - Recomputes the full chain and prints the first broken row number.
   - Exits with code 1 if tampering is detected.

**Acceptance criteria:**
- [ ] Scenario 7: simultaneous outflow across 3 channels triggers automatic freeze in ≤ 5 seconds.
- [ ] Scenario 8: `grant_permission` is held (neither allowed nor blocked).
- [ ] Scenario 12: modifying a row as superuser is detected at the exact broken row.
- [ ] Single-operator breaker reset fails.
- [ ] Scenario 11: when the guard is down, the signing gateway rejects everything.

---

### SEC-4: Red Team and Integration (Team Lead: Thaer)

**Goal:** Prove with numbers that the attack succeeds without the guard and fails with it — and break the guard before the judges try.

**Files:** `simulator/attacks/rogue/Dockerfile`, `simulator/attacks/binance_replay.py`, `scripts/run_baseline.py`, `scripts/run_guarded.py`, `scripts/report.py`, `guard/policies.yaml`, `docs/DEMO.md`.

**Tasks in order:**

1. **Rogue container:**
   - Different base image from `payments_svc` so its digest never matches.
   - Mounts a copy of `payments_svc`'s client cert and key ("stolen credentials").
   - Runs under compose profile `attack`.

2. **`binance_replay.py --duration 120 --rate 50`:**
   - Concurrent sign requests across SWIFT, RTGS, and CliQ to attacker beneficiaries with no approval chain.
   - In `legacy` mode calls signer directly; in `guarded` mode calls the guard.

3. **Baseline** (`run_baseline.py`): runs the attack without guard and writes `results/baseline.json` (amount stolen, duration, operation count).

4. **Guarded** (`run_guarded.py`):
   - Same attack with the same seed.
   - Writes `results/guarded.json` (loss, time from first malicious request to first block, protected amount).

5. **Red team attempts:** each becomes an automated test documented in `docs/RED_TEAM.md`:
   - Spoofing `X-Client-CN` by calling the guard directly without nginx (must fail due to network isolation).
   - Replaying or expiring a signing token.
   - Event signed with a key not authorized to emit that event type.
   - Smurfing a large amount into small payments.
   - Sending requests while the guard is restarting.

6. **Integration:**
   - Review every PR touching `guard/`.
   - Manage `policies.yaml`.
   - Ensure the full `make test` suite runs cleanly every evening.

7. **Report and demo:**
   - `report.py` writes `results/metrics.md` with the 12-scenario table and the 4 metrics.
   - `docs/DEMO.md` holds the 3-minute live demo script.
   - Record a backup demo video.

**Acceptance criteria:**
- [ ] `make baseline` shows losses in the millions.
- [ ] `make guarded` shows loss < 1% of baseline and detection time < 5 seconds.
- [ ] Every red team attempt in `RED_TEAM.md` has a clear result (pass/fail) plus fix if needed.
- [ ] At least two timed full rehearsals before Nov 24.

---

## 4. Dependency Handoffs

| Recipient | Waiting For | From | Due |
| --- | --- | --- | --- |
| AI-2, AI-3 | `data/sim/*.parquet` | AI-1 | Nov 21 evening |
| AI-3 | `markov.py` | AI-2 | Nov 22 noon |
| SEC-3 | `baselines.json` | AI-3 | Nov 22 noon |
| Guard logic | Real `anomaly.score` replacing stub | AI-3 | Nov 22 evening |
| SEC-4 | Guard with SEC-1 and SEC-2 | SEC-1, SEC-2 | Nov 22 morning |
| Everyone | `registry.json` and certs | SEC-1, SEC-2 | Nov 21 noon |
| SEC-4 | `ai_eval.md` | AI-3 | Nov 23 |

## 5. Project Definition of Done

- [ ] `make setup && make up && make test` pass on a clean machine offline.
- [ ] All 12 scenarios are green.
- [ ] `results/metrics.md` contains all 4 metrics with real numbers (honestly noting any missed target).
- [ ] `make demo` tells the complete story, and the backup video is recorded.
- [ ] The three slides are ready, and every member can explain their component in one minute.
