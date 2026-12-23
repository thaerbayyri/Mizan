# Flow Guard: Detailed Task Distribution

Last updated: Nov 21, 2026 · @bmt

This document is every member's reference: what to build, where to write code, what to receive from others, what to hand over, and when a task is considered done. The full technical specification is in `flow-guard-claude-code-prompt.md` (`docs/SPEC.md`). If this document conflicts with it, the specification is the source of truth.

---

## 0. Working Rules for Everyone

- **Branches:** Each member works on a named branch such as `ai/data` or `sec/provenance` and opens a Pull Request to `main`. No PR is merged until `make test` passes and another member reviews it.
- **Code:**
  - Python 3.11 with type hints.
  - Every rule is a small pure function testable without Docker.
  - `ruff` clean before every commit.
- **Determinism:** Any code with randomness accepts `--seed`, defaulting to `42`.
- **Secrets:** Keys and certificates never enter git. They are generated in `infra/secrets/`, which is in `.gitignore`.
- **Blockers:** Anyone blocked for more than an hour posts in the team group using the format: what the problem is, what was tried, and what is needed.
- **Numbers:** Every number appearing in slides must come from a re-runnable script in `scripts/`. No hand-typed numbers.

### Timeline

| Date | Deliverable |
| --- | --- |
| Nov 21 (Today) | Shared contracts in Section 1 approved before noon. Deterministic controls complete. AI team prepares data. |
| Nov 22 | Models trained and integrated into the guard. Binance attack blocked on first request. |
| Nov 23 | All 12 scenarios pass, and all 4 metrics are computed. |
| Nov 24 | Dashboard, 3 slides, backup demo video, and full dress rehearsal. |

---

## 1. Shared Contracts Between Teams

Approved today and changed only with approval from the team lead and the affected member.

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

- Amounts are strings with 3 decimal places, because JOD is divided into 1,000 fils.
- Timestamps are UTC in ISO-8601 format.
- Canonical JSON is written as:

```python
json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
```

### 1.2 Training Data Files (from AI Team to Everyone)

- **Path:** `data/sim/day_XX.parquet`, from `day_01` to `day_14`. Day 14 is held out for testing and is never used in training.
- **Columns:** Same fields as the event envelope without `sig`, plus `is_attack` (`bool`), which is always `false` on normal days.
- **Metadata file** `data/sim/meta.json` contains:
  - The seed used.
  - Number of payments per day.
  - List of employees and their roles.

### 1.3 `baselines.json` (from AI Team to Circuit Breaker)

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

- Keys `"0"` through `"23"` are hours of the day in `Asia/Amman` time.
- If an hour has no data, the circuit breaker uses the static cap from `policies.yaml`.

### 1.4 Model Interface (from AI Team to Guard Logic)

```python
# guard/anomaly/__init__.py
@dataclass
class AnomalyResult:
    score: float              # 0..1, higher means more anomalous
    is_anomalous: bool        # score >= threshold
    top_factors: list[str]    # human-readable reasons, max 3
    model: str                # "markov" | "iforest" | "combined"

def score(req: AuthorizeRequest, history: list[Event]) -> AnomalyResult: ...
```

- **Latency budget:** Must execute in under 10 ms.
- **On failure:** If it raises an exception, the guard treats it as "unknown" and adds `UNUSUAL_SEQUENCE`, so the request is held rather than blocked.
- **Until the model is ready:** `guard/anomaly/stub.py` always returns `is_anomalous=False`. The security team integrates against it from day one.

### 1.5 Reason Codes

- Every new reason code is added to `guard/reasons.py` with both Arabic and English text in the same PR.
- An automated test verifies that no code lacks text.

---

## 2. AI Team

### AI-1: Data and Simulation

**Goal:** A mock bank that behaves like a real bank. Simulated data is what the models learn from; if it is unrealistic, nothing in the demo will be convincing.

**Files:** `simulator/offline_generator.py`, `simulator/normal_day.py`, `simulator/seed_data.py`, `simulator/attacks/scenarios.py` (scenarios 6 and 9 only).

**Tasks in order:**

1. **Seed master data** (`seed_data.py`), written to Postgres and `data/seed/*.json`:
   - 2,000 accounts, each with a kind (individual or company) and daily limit.
   - 5,000 beneficiaries with Jordanian IBAN format `JO\d{2}[A-Z]{4}\d{22}`.
   - 60 employees: 30 makers, 25 checkers, and 5 reviewers.
   - Each maker normally works with 2 or 3 fixed checkers. This is important for scenario 9.
   - 20 beneficiaries marked `is_attacker=true`, used only for calculating loss.

2. **Day generator** (`offline_generator.py --days 14 --seed 42`):
   - Business days are Sunday through Thursday. Friday and Saturday are nearly empty at 2% of business-day volume.
   - Intraday traffic profile:
     - Peak between 09:00 and 12:00.
     - Quiet dip between 13:00 and 14:00.
     - Decline after 16:00.
     - Near zero at night.
   - Log-normal amounts per channel:

     | Channel | Median | Upper cap | Share of traffic |
     | --- | --- | --- | --- |
     | CliQ | ~80 JOD | 5,000 | 70% |
     | RTGS | ~15,000 JOD | 500,000 | 20% |
     | SWIFT | ~40,000 JOD | 2,000,000 | 10% |

   - Payroll is a large batch on the last business day of the month, between 10:00 and 11:00, via `payroll_svc`.
   - 5,000 to 20,000 payments per day.
   - Every payment generates its full event chain with realistic delays: approval 2 to 40 minutes after creation, and signing 5 to 120 seconds after limit check.
   - Payments above 50,000 JOD receive two approvals from distinct checkers.
   - 3% of beneficiaries each day are brand-new beneficiaries.

3. **Live traffic** (`normal_day.py --rate 10 --duration 600`):
   - Sends real payments through the live services using the same distributions as the offline generator so traffic appears on the dashboard during the demo.

4. **Scenario 6 data:** 300 distinct accounts, each withdrawing between 800 and 1,500 JOD (below every individual limit) within 3 minutes.

5. **Scenario 9 data:**
   - A maker and checker who have never worked together before.
   - Properly formatted approvals at 02:30 AM.
   - 5 consecutive transfers to new beneficiaries.

**Inputs from others:** Event envelope (Section 1.1), and service URLs from the mock bank team.

**Deliverable:** `data/sim/day_01..14.parquet` and `meta.json` **before the end of Nov 21**. The rest of the AI team is blocked on this.

**Acceptance criteria:**
- [ ] `python simulator/offline_generator.py --days 14 --seed 42` finishes in under 5 minutes and produces identical output every run.
- [ ] A simple plot (notebook or PNG in `docs/figures/`) showing hourly traffic and amount distribution per channel.
- [ ] Zero payments on normal days violate the maker/checker rule or state ordering. Verified by `tests/unit/test_generator.py`.
- [ ] `normal_day.py` runs for 10 minutes against the mock bank without errors.

---

### AI-2: Sequence Model (Markov)

**Goal:** Captures an unusual "way" of operating even when every individual step is valid. This model is the sole line of defense against employee collusion (scenario 9).

**Files:** `guard/anomaly/markov.py`, `guard/anomaly/tokens.py`, `tests/unit/test_markov.py`.

**Tasks in order:**

1. **Event tokenization** (`tokens.py`): each event becomes a token combining type and context, e.g. `APPROVED|swift|hour=night`. Extra tokens inserted into the sequence:
   - **Hour bucket:** `work` (08:00–16:00), `evening` (16:00–22:00), `night` (all other hours).
   - **Amount bucket:** `S` (< 1,000), `M` (up to 50,000), `L` (> 50,000).
   - **Maker-checker pair:** `pair=known` if they worked together in training data, else `pair=new`.
   - **Beneficiary:** `ben=new` or `ben=known`.

2. **Training:**
   - One transition matrix per service from `day_01` through `day_12`.
   - Laplace smoothing with `alpha=1` so no probability is zero.
   - Save output to `models/markov.joblib`.

3. **Scoring:**
   - Raw score = mean negative log-probability of transitions in the payment chain.
   - Mapped to `[0, 1]` using the empirical score distribution from training data (percentile rank).

4. **Human-readable factors:**
   - The 2 rarest transitions in the chain are translated into readable text (e.g., "nighttime approval by an employee pair that has never worked together").
   - Placed in `top_factors`.

5. **Performance measurement** on `day_13`:
   - Score distribution.
   - Share of payments exceeding candidate thresholds 0.95, 0.99, and 0.995.

**Inputs from others:** Data from AI-1. You can start earlier using 200 hand-designed payments to write code and tests.

**Deliverable:**
- `markov.py` with `fit(events)` and `score(chain) -> (float, list[str])`.
- `models/markov.joblib`.

**Acceptance criteria:**
- [ ] A normal payment from `day_14` scores below threshold in 99.5% or more of cases.
- [ ] Every scenario 9 payment scores above threshold.
- [ ] Single-chain `score` latency is under 2 ms.
- [ ] All `top_factors` are human-readable text with no raw internal tokens like `pair=new`.

---

### AI-3: Isolation Forest, Training, and Evaluation

**Goal:** Captures abnormal "volume" and "rhythm" — such as bursts of many small operations — and turns the entire team's work into honest numbers for the presentation.

**Files:** `guard/anomaly/features.py`, `iforest.py`, `combined.py`, `train.py`, `evaluate.py`, `guard/anomaly/__init__.py` (interface from Section 1.4).

**Tasks in order:**

1. **Features** (`features.py`): per service, per minute:
   - Operation count.
   - Sum of amounts.
   - Mean amount.
   - Distinct beneficiaries.
   - New beneficiaries.
   - New operation types for this service.
   - Distinct channels.
   - Distinct actors.
   - Hour encoding: `sin` and `cos` of the hour of day.
   - Business day indicator.

   The same code must work in two places: on parquet files during training, and on a live Redis window inside the guard.

2. **Isolation Forest** (`iforest.py`):
   - `n_estimators=200`, `contamination="auto"`, `random_state=42`.
   - Trained on `day_01` through `day_12`.

3. **Combined model** (`combined.py`):
   - Final score = `max(markov, iforest)`.
   - `is_anomalous` is true if either model exceeds its threshold.
   - `top_factors` combined from both models.

4. **Threshold calibration** (`train.py`):
   - On `day_13`, choose thresholds so that model-induced holds do not exceed 0.4%, leaving headroom for rule-based holds under the 0.5% ceiling.
   - Write thresholds to `models/thresholds.json`.

5. **`baselines.json`:** Computed from `day_01` through `day_12` following Section 1.3 and handed over to the containment track (SEC-3).

6. **Evaluation** (`evaluate.py`): writes `results/ai_eval.md` containing:
   - False-positive rate on `day_14`.
   - Detection rate on scenarios 6 and 9.
   - Score distributions.
   - Execution latency.

7. **Single command:** `make train` runs generator, training, and evaluation in sequence.

8. **Tests:** `tests/scenarios/test_06_smurfing.py`, `test_09_collusion.py`, and `test_10_normal_day.py`.

**Inputs from others:** Data from AI-1 and `markov.py` from AI-2.

**Deliverable:** `models/*.joblib`, `thresholds.json`, `baselines.json`, `results/ai_eval.md`, and `anomaly.score` ready to replace `stub.py`.

**Acceptance criteria:**
- [ ] `make train` runs from scratch in under 10 minutes.
- [ ] False-positive rate on `day_14` is below 0.5%.
- [ ] Scenario 6 raises risk within the first minute.
- [ ] Full `anomaly.score` p95 latency is under 10 ms.
- [ ] Numbers in `ai_eval.md` match what appears in the slides.

---

## 3. Cybersecurity Team

### SEC-1: Provenance and Identity

**Goal:** This control alone stops the Binance attack (scenario 1). A rogue container holding a valid stolen certificate must be rejected because its code image is not approved.

**Files:** `infra/certs/gen_certs.sh`, `infra/nginx/*.conf`, `guard/attestor.py`, `guard/provenance.py`, `scripts/pin_images.py`.

**Tasks in order:**

1. **Certificates** (`gen_certs.sh`):
   - Local CA.
   - One certificate per service with CN equal to `service_id`: `payments_svc`, `approvals_svc`, `limits_svc`, `payroll_svc`, `guard`, `signer_gateway`.
   - Output in `infra/secrets/certs/`; each service mounts only its own files.

2. **nginx in front of the guard:**
   - `ssl_verify_client on`, with `ssl_client_certificate` pointing to `ca.crt`.
   - Forwards headers `X-Client-CN` and `X-Real-IP`.
   - The guard is reachable only on the `guard_internal` network.
   - **Test:** request without a client certificate is rejected by nginx itself.

3. **nginx in front of the signing gateway:** Same setup. In `guarded` mode only `CN=guard` is accepted.

4. **Attestor** (`attestor.py`):
   - Queries `docker-socket-proxy` with read-only container access (`CONTAINERS=1`), calling `GET /containers/json`.
   - Maps the client IP to the container and retrieves `ImageID`.
   - Caches results for 10 seconds.
   - If Docker does not respond, treats the source as untrusted (fail-closed).

5. **Image pinning** (`pin_images.py`):
   - Run after `docker compose build`.
   - Writes `guard/trusted_images.lock.json` in the format `{service_id: [image_id]}`.
   - The `rogue` image is never pinned.

6. **Provenance decision** (`provenance.py`): `trusted(cn, ip, op_type)` returns true only if all three conditions hold:
   - CN exists in `services`.
   - Image digest is in the lock file.
   - Operation type is in `allowed_ops` for that service.

**Acceptance criteria:**
- [ ] `tests/scenarios/test_01_rogue_container.py`: rogue container carrying the real `payments_svc` certificate still has its first request blocked with `UNTRUSTED_SOURCE`.
- [ ] `payroll_svc` requesting `outgoing_transfer` is blocked.
- [ ] Stopping `docker-socket-proxy` causes all requests to be blocked; none are allowed.
- [ ] `docs/DECISIONS.md` explains why the guard independently attests the container image instead of trusting self-reported headers.

---

### SEC-2: Approval Chain Integrity

**Goal:** No signing without a complete, valid, unforgeable approval chain.

**Files:** `infra/keys/gen_keys.py`, `bank/common/signing.py`, `guard/state_machine.py`, `guard/idempotency.py`, `guard/policies.py`.

**Tasks in order:**

1. **Keys** (`gen_keys.py`):
   - Ed25519 key pair per service.
   - Private keys in `infra/secrets/keys/<svc>.pem`.
   - Public keys in `infra/keys/registry.json`, the only key file the guard reads.

2. **Signing** (`signing.py`):
   - `sign_event(event, private_key)` and `verify_event(event, registry)` over canonical JSON.
   - **Test:** modifying any single character in an event fails verification.

3. **Policies** (`policies.py`):
   - pydantic models for `policies.yaml`.
   - Invalid policy prevents the guard from starting.

4. **State machine** (`state_machine.py`): `evaluate(events, policy, now)` returns `ok` and a list of reasons. Checks:
   - **Event signature** → `BAD_EVENT_SIGNATURE`
   - **Authorized emitter** (e.g., `APPROVED` only from `approvals_svc`) → `UNAUTHORIZED_EMITTER`
   - **Strict ordering without skips or duplicates** → `INCOMPLETE_CHAIN`
   - **Maker differs from checker** → `MAKER_IS_CHECKER`
   - **Two distinct checkers above threshold, neither is the maker** → `DUAL_APPROVAL_MISSING`
   - **Step timeouts** → `STEP_TIMEOUT`
   - **Matching amount, channel, and beneficiary across all events and the request** → `CHAIN_MISMATCH`

5. **Idempotency** (`idempotency.py`):
   - `claim(payment_id)` using `SET authorized:{id} NX EX 86400`.
   - Second request → `DUPLICATE_SIGN_REQUEST`.

**Acceptance criteria:**
- [ ] Unit test for every rule: at least one passing and one failing case.
- [ ] Scenarios 2, 3, 4, and 5 pass in `tests/scenarios/`.
- [ ] An amount altered between `APPROVED` and the signing request is blocked.
- [ ] `evaluate` latency for a 7-event chain is under 5 ms.

---

### SEC-3: Containment and Audit

**Goal:** Even if a malicious operation slips through, loss stays small and every action is recorded in a tamper-evident way.

**Files:** `guard/circuit_breaker.py`, `guard/sensitive_ops.py`, `guard/review.py`, `guard/audit_log.py`, `scripts/verify_audit.py`, `infra/sql/init.sql` (tables owned by this track).

**Tasks in order:**

1. **Circuit breaker:**
   - Sliding windows of 60 s and 600 s on Redis ZSETs per account, per channel, and globally. Tracks count and sum.
   - **Threshold** is the lesser of the static cap in YAML and `mean + 4 * std` from `baselines.json`. Until the file arrives, static caps are used.
   - **3 or more channels breaching their limit in the same minute** triggers `GLOBAL_FROZEN` with reason `MULTI_CHANNEL_OUTFLOW`.
   - **State ladder:** `NORMAL` → `HOLD_NEW` → `CHANNEL_FROZEN` → `GLOBAL_FROZEN`.
   - **Reset:** `POST /breaker/reset` from two distinct operators within 10 minutes, recorded in the audit log.

2. **Sensitive operations:** Always held for human review when:
   - Type is in `sensitive_ops`.
   - Operation type is new for this service.
   - New beneficiary with amount ≥ 20,000 JOD.
   - Amount ≥ 50,000 JOD outside business hours (Sun–Thu, 08:00–16:00 `Asia/Amman`).

3. **Review queue:**
   - Table `review_queue` and `POST /review/{id}`.
   - Reviewer cannot be the maker or any checker.
   - Sensitive items require two reviewers.

4. **Audit log:**
   - `hash = sha256(prev_hash + canonical_json(row))`.
   - `pg_advisory_xact_lock` to prevent concurrent write races.
   - Trigger preventing `UPDATE` and `DELETE`.
   - The guard's database user has `INSERT` and `SELECT` only.

5. **`verify_audit.py`:**
   - Recomputes the full chain and prints the ID of the first broken row.
   - Exits with status code `1` on any break.

**Acceptance criteria:**
- [ ] Scenario 7: simultaneous outflow from 3 channels triggers automatic freeze within 5 seconds or less.
- [ ] Scenario 8: `grant_permission` is held — neither blocked nor allowed.
- [ ] Scenario 12: modifying a row as superuser is detected at the exact row ID.
- [ ] Reset by a single operator fails.
- [ ] Scenario 11: guard down causes the signing gateway to reject everything.

---

### SEC-4: Red Team and Integration (Team Lead: Thaer)

**Goal:** Prove with numbers that the attack succeeds without the guard and fails with it — and break the guard before the judges try to.

**Files:** `simulator/attacks/rogue/Dockerfile`, `simulator/attacks/binance_replay.py`, `scripts/run_baseline.py`, `scripts/run_guarded.py`, `scripts/report.py`, `guard/policies.yaml`, `docs/DEMO.md`.

**Tasks in order:**

1. **Rogue container:**
   - Different image from `payments_svc` so its digest differs.
   - Mounts copies of `payments_svc` certificate and key ("stolen credentials").
   - Launched under compose profile `attack`.

2. **`binance_replay.py --duration 120 --rate 50`:**
   - Concurrent signing requests across SWIFT, RTGS, and CliQ to attacker beneficiaries with no approval chain.
   - In `legacy` mode requests go directly to the signer; in `guarded` mode they go to the guard.

3. **Baseline** (`run_baseline.py`): runs the attack without the guard and writes `results/baseline.json` with stolen amount, duration, and request count.

4. **Guarded** (`run_guarded.py`):
   - Same attack with the same seed.
   - Writes `results/guarded.json` with stolen amount, time from first malicious request to first block, and protected amount.

5. **Attempts to break the guard:** Every attempt becomes an automated test documented in `docs/RED_TEAM.md`:
   - Spoofing `X-Client-CN` by calling the guard directly bypassing nginx (must fail via network isolation).
   - Reusing an authorization token or using it after expiry.
   - Event signed with a key of a service not authorized to emit it.
   - Splitting a large amount into small transfers.
   - Sending requests while the guard restarts.

6. **Integration:**
   - Review every PR touching `guard/`.
   - Maintain `policies.yaml`.
   - Ensure full `make test` runs every evening.

7. **Report and demo:**
   - `report.py` writes `results/metrics.md` with the 12-scenario table and 4 metrics.
   - `docs/DEMO.md` is the 3-minute live demo script.
   - Record a backup demo video.

**Acceptance criteria:**
- [ ] `make baseline` shows losses in the millions.
- [ ] `make guarded` shows loss < 1% of baseline and detection time < 5 seconds.
- [ ] Every red-team attempt in `RED_TEAM.md` has a clear result (pass/fail) and fix if needed.
- [ ] Full timed rehearsal completed at least twice before Nov 24.

---

## 4. Dependency Handoffs

| Recipient | Waiting for | From | Due |
| --- | --- | --- | --- |
| AI-2, AI-3 | `data/sim/*.parquet` | AI-1 | Nov 21 evening |
| AI-3 | `markov.py` | AI-2 | Nov 22 noon |
| SEC-3 | `baselines.json` | AI-3 | Nov 22 noon |
| Guard logic | Real `anomaly.score` replacing stub | AI-3 | Nov 22 evening |
| SEC-4 | Guard integrated with SEC-1 & SEC-2 | SEC-1, SEC-2 | Nov 22 morning |
| Everyone | `registry.json` and certificates | SEC-1, SEC-2 | Nov 21 noon |
| SEC-4 | `ai_eval.md` | AI-3 | Nov 23 |

## 5. Project Definition of Done

- [ ] `make setup && make up && make test` passes on a clean offline machine.
- [ ] All 12 scenarios are green.
- [ ] `results/metrics.md` contains all 4 metrics with real computed numbers (even if a target is missed, stated honestly).
- [ ] `make demo` tells the complete story, and the backup video is recorded.
- [ ] The 3 slides are ready, and every member can explain their component in 1 minute.
