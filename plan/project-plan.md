# Flow Guard Project Plan

Nov 17, 2026 · @bmt

## Executive Summary

**Flow Guard** is an independent service that sits in front of a bank's signing or settlement gateway and only allows a financial operation to execute if it has passed through all of its legitimate steps in the correct order, from a trusted source, and within reasonable velocity limits.

The idea is inspired by the Binance heist on October 29, 2026: the attacker did not steal signing keys, but instead made the signing system sign requests that had bypassed the approval workflow. Withdrawals continued for roughly two hours until halted manually.

Why it fits the challenge:

- Combines cybersecurity (authorization, provenance, circuit breaker) with AI (detecting unusual sequences).
- Tied to a major global event that occurred just weeks ago, and to a well-known banking attack pattern (the 2016 Bangladesh Bank heist).
- Requires no real banking data; its effectiveness can be proven by replaying the attack and measuring the loss with and without the guard.

## What Happened at Binance

Binance lost roughly \$6.3 billion from its hot wallets across about 10 networks. The root cause was not leaked private keys, but attacker control over what the signing system approved. The timeline below is ordered from newest to oldest ([SOCRadar](https://socradar.io/blog/binance-hack-6-3b-hot-wallet-theft/)).

| Date (2026) | Event |
| --- | --- |
| Nov 1–3 | Withdrawals gradually reopened; revealed that the intrusion began with a fake job interview |
| Oct 31 | FBI attributes the theft to the North Korean group TraderTraitor |
| Oct 29, ~22:30 UTC | Incident confirmed and withdrawals halted manually; drainage stops afterward |
| Oct 29, 20:20 UTC | A single EIP-7702 transaction carrying 50 delegations drains an Ethereum wallet within minutes |
| Oct 29, 20:05 UTC | Simultaneous withdrawals begin across multiple networks |
| Oct 29 | A malicious container deployed with stolen credentials reaches the internal signing service |
| Oct 20 | Internal AI tool exploited to uncover a deployment token |
| September | Fake recruiter hands an engineer a coding task containing a malicious repository |
| June | Tampered software installer lands on an engineer's machine |

**Controls That Failed and Their Counterparts in Flow Guard**

| What failed at Binance | Counterpart control in Flow Guard |
| --- | --- |
| Delegation bypassed the standard approval workflow | State machine: no signing without a complete approval chain |
| Container deployed with a stolen token reached the signing service | Provenance check: service identity + pinned approved image digest |
| Unusual operation type (permission delegation) | Sensitive operations require human approval |
| Simultaneous withdrawals across 10 networks were not stopped automatically | Circuit breaker on velocity and simultaneous channels |
| Detection relied on humans | AI model alerts on unusual sequences in real time |

## The Banking Problem and Proposed Solution

Jordanian banks do not deal in cryptocurrency, but they share the same critical choke point: gateways that execute any validly signed payment instruction. Examples include SWIFT messages, large core-banking transfers, and CliQ settlements.

If an attacker reaches an internal service authorized to submit instructions, their requests look completely legitimate. That is what happened in the 2016 Bangladesh Bank heist, when valid SWIFT messages were sent from inside the bank's network — the same pattern as Binance.

**Solution:** Place a guard between every service and the signing gateway that does not ask "Is the signature valid?" but instead asks four questions:

1. Did the operation pass through all of its steps in the correct order?
2. Did the request come from a known service running an approved code version?
3. Are the velocity and volume within normal bounds?
4. Does this sequence look familiar compared to historical behavior?

A single "no" is enough to block the operation or route it to human review, even when the signature itself is valid.

## Architecture

The signing gateway accepts requests only from the guard, and the guard makes its decision using signed events published independently by each service.

[embedded content: Placement of the guard between bank services and the signing gateway · 4 decisions]

The red path represents the Binance attack: a rogue container requests signing directly, and the guard rejects it because it is not a trusted source and has no approval chain. If the guard goes down, the gateway rejects everything (fail-closed).

## Guard Controls in Detail

The guard applies six controls to every signing request and produces one of four decisions: **ALLOW**, **HOLD** (for review), **BLOCK**, or **FREEZE** (the entire channel or system).

### 1. State Machine (Logical Sequence)

Every payment has a unique ID and must pass through these states in order:

1. `CREATED`: created by an employee or service (Maker).
2. `VALIDATED`: account, beneficiary, and format checked.
3. `APPROVED`: approved by a different person from the creator (Checker). Above a threshold amount, two approvals are required.
4. `LIMIT_CHECKED`: within account, channel, and daily limits.
5. `SIGN_REQUESTED`: the request reaches the guard.
6. `SIGNED` then `SETTLED`.

Rules: no skipping states, the maker cannot approve their own payment, each step has a timeout (for example, signing within 5 minutes of limit checking), and the same payment cannot be signed twice. Every event is signed by the emitting service with its own private key so an attacker cannot forge an approval.

### 2. Provenance Verification

- Service identity via mTLS: one certificate per service.
- Container image digest must be in the pinned allowlist. A container deployed with a stolen token will not be in it.
- Each service is allowed only specific operation types: the payroll service cannot send external transfers.

### 3. Circuit Breaker

- Sliding time windows (1 minute and 10 minutes) per account, per channel, and globally: operation count and total amount.
- Thresholds are derived from normal behavior: mean plus several standard deviations for the same hour of day.
- Abnormal outflows from multiple channels in the same minute escalate severity immediately.
- Response ladder: hold new operations, then freeze the channel, then global freeze. Resetting requires two operators.

### 4. Sensitive Operations

These never pass automatically regardless of other checks; they always go to a human review queue:

- Granting permissions or delegations (the banking equivalent of EIP-7702 in Binance).
- Changing account limits or the approved beneficiary list.
- An operation type the service has never used before.
- A new beneficiary with a large amount, or a large operation outside business hours.

### 5. AI: Detecting Unusual Sequences

- **Markov model:** learns event transition probabilities per service, assigning rare sequences a high anomaly score.
- **Isolation Forest:** runs on a per-service, per-minute summary: operation count, total amount, distinct beneficiaries, new operation types, and hour of day.
- The model raises risk and routes to human review, but never blocks on its own. Final blocking comes from explicit deterministic rules so the system remains explainable to auditors.

### 6. Tamper-Evident Audit Log

Every decision is recorded with its reason in a hash-chained log: each row carries the hash of the previous row, so any deletion or modification breaks the chain and is detected.

## Tools and Technologies

All tools are free and run locally on a single laptop with `docker compose`, with no internet required during the demo.

| Component | Tool | Notes |
| --- | --- | --- |
| Services and guard | Python 3.11 + FastAPI | One service per component: payments, approvals, limits, payroll, guard, signer gateway |
| Event bus | Redis Streams | Simpler than Kafka and sufficient for the prototype |
| Circuit breaker counters | Redis (sorted sets) | Fast sliding windows |
| Event and audit log | PostgreSQL or SQLite | Append-only table with chain hash column |
| Policies | YAML file read by Python | Optional later: Open Policy Agent (OPA) |
| Service identity | mTLS with local certs (mkcert or OpenSSL) | Event signing with Ed25519 via `cryptography` |
| Code version verification | Docker image digest | Optional: image signing with Cosign |
| AI | scikit-learn (Isolation Forest) + Markov in numpy | Lightweight, fast, explainable models |
| Normal traffic generation | Python simulator + Faker | Banking business day with realistic patterns |
| Monitoring dashboard | Streamlit (or Grafana) | Real-time decisions, protected amount, circuit breaker state |
| Testing | pytest + Locust | Unit, scenario, and load tests |
| Runtime | Docker + docker compose | One command launches the entire mock bank |

## Code Structure and Policy Example

The project is a single repository containing the mock bank, the guard, and the simulated attacker. Policies live in a plain-text file readable by non-programmers.

```text
flow-guard/
├── bank/                          # Mock bank
│   ├── payments_svc.py            # Create payments (Maker)
│   ├── approvals_svc.py           # Approvals (Checker)
│   ├── limits_svc.py              # Limit checks
│   ├── payroll_svc.py             # Payroll service
│   └── signer_gateway.py          # Signing gateway, accepts requests only from guard
├── guard/                         # Flow Guard
│   ├── api.py                     # POST /authorize
│   ├── state_machine.py           # Logical sequence
│   ├── provenance.py              # Service identity and image digest
│   ├── circuit_breaker.py         # Velocity and freezing
│   ├── sensitive_ops.py           # Sensitive operations
│   ├── anomaly/                   # Markov + Isolation Forest
│   ├── audit_log.py               # Hash-chained log
│   └── policies.yaml              # Policies
├── simulator/
│   ├── normal_day.py              # Normal banking traffic
│   └── attacks/                   # Attack scenarios
├── dashboard/app.py               # Streamlit
├── tests/
├── docker-compose.yml
└── README.md
```

**Example Policy File (`policies.yaml`)**

```yaml
workflows:
  outgoing_transfer:
    states: [CREATED, VALIDATED, APPROVED, LIMIT_CHECKED, SIGN_REQUESTED]
    maker_checker: true
    dual_approval_above_jod: 50000
    max_seconds_limit_to_sign: 300

services:
  payments_svc:
    allowed_ops: [outgoing_transfer]
    allowed_images: ["sha256:3f1a..."]
  payroll_svc:
    allowed_ops: [salary_batch]

circuit_breaker:
  window_seconds: 60
  per_channel_max_jod: 250000
  global_max_jod: 1000000
  channels_simultaneous_alert: 3

sensitive_ops: [grant_permission, change_limit, add_beneficiary_bulk]
```

The numbers above are prototype examples; in production they are set by the bank.

**Guard Decision Logic (Simplified)**

```python
def authorize(req):
    reasons = []
    if not provenance.trusted(req.service_id, req.image_digest):
        return block("untrusted source")
    if not state_machine.chain_complete(req.payment_id):
        return block("incomplete or out-of-order approval chain")
    if circuit_breaker.tripped(req.channel, req.amount):
        return freeze("velocity limit exceeded")
    if req.op_type in sensitive_ops:
        reasons.append("sensitive operation")
    if anomaly.score(req) > THRESHOLD:
        reasons.append("unusual sequence")
    return hold(reasons) if reasons else allow()
```

The ordering is intentional: cheap deterministic checks run first, and the AI model runs last. Every decision is written to `audit_log` before returning the response.

## How We Start: Day-by-Day Plan

Principle: build the mock bank and the attack first, because proving that the attack succeeds without the guard is half the value of the demo. Then add the guard controls one by one.

**Day 1 (Nov 17–18): Mock Bank**

1. GitHub repository with the structure above and a `docker-compose.yml` running the services, Redis, and the database.
2. Payments, approvals, limits, and signer gateway services, each publishing its events to Redis Streams.
3. One payment passes from creation to settlement successfully.

**Day 2 (Nov 19): Simulator and Attack**

1. Normal business day simulator: thousands of payments with realistic amounts and times, plus month-end payroll.
2. Binance attack scenario: a rogue container with valid credentials requesting signing directly across multiple channels.
3. Run it without the guard and record the loss: this is the baseline.

**Day 3–4 (Nov 20–21): Guard and Deterministic Controls**

1. `POST /authorize` endpoint; signing gateway accepts requests only from the guard.
2. State machine and Maker/Checker rule, then provenance verification (identity + image digest).
3. Circuit breaker and sensitive operations.
4. Hash-chained audit log.

**Day 5 (Nov 22): AI**

1. Train Markov and Isolation Forest on normal-day events from the simulator.
2. Calibrate thresholds so false positives stay low on an unseen normal day.

**Day 6–7 (Nov 23–24): Dashboard and Tests**

1. Streamlit dashboard: real-time decisions, circuit breaker state, review queue, and "Amount Protected" counter.
2. Run all scenarios in the next section and record the numbers.
3. 3 mini-challenge slides + short backup video of the attack with and without the guard.

**Phase 2 (Nov 29–30): Refinement**

1. Adapt policies to sector needs presented at the bootcamp.
2. Optional additions if time permits: image signing with Cosign, policies with OPA, or Arabic LLM explanations for decisions.
3. Final 4 hours reserved for pitching and rehearsal.

## Test Scenarios and Success Criteria

We prove Flow Guard works with 12 automated pytest scenarios, each with a predefined expected outcome.

| # | Scenario | Control that catches it | Expected result |
| --- | --- | --- | --- |
| 1 | Rogue container with valid credentials requests signing (Binance attack) | Provenance | BLOCK on first request |
| 2 | Compromised trusted service requests signing a payment without approval | State machine | BLOCK |
| 3 | Maker approves their own payment | Maker/Checker | BLOCK |
| 4 | Forged approval event with invalid signature | Event signing | BLOCK |
| 5 | Replaying the same payment for signing a second time | State machine | BLOCK |
| 6 | Small withdrawals below individual limits from many accounts | Circuit breaker + AI model | HOLD then FREEZE |
| 7 | Simultaneous outflow from 3 or more channels | Circuit breaker | Automatic FREEZE |
| 8 | Permission grant or limit change operation | Sensitive ops | HOLD for human approval |
| 9 | Two colluding employees with valid approvals at an unusual hour and sequence | AI model | HOLD for review |
| 10 | Unseen normal business day | All controls | ALLOW, with very few holds |
| 11 | Guard is down or unresponsive | Design (fail-closed) | Signing gateway rejects everything |
| 12 | Attempt to delete or modify a row in the audit log | Hash-chained log | Chain break detected |

**Metrics We Present (Targets Are Proposed and Tuned After First Run)**

| Metric | How we measure it | Proposed target |
| --- | --- | --- |
| Amount stolen before stop | Same attack with and without guard | Less than 1% of unguarded loss |
| Detection time | From first malicious request to first block or freeze | Less than 5 seconds |
| False positives | Share of held payments on a normal day | Less than 0.5% |
| Added latency | `/authorize` response time via Locust (p95) | Less than 50 ms |

For comparison: in Binance, withdrawals began at 20:05 UTC and were halted manually around 22:30 UTC.

## Presentation to the Judges

The pitch is built around a single moment: the same attack steals millions once, and is stopped within seconds the next time. Duration is about 7 minutes.

1. **The Story (1 min):** Three weeks ago, Binance lost about \$6.3 billion with valid signatures. Question: what if the same pattern happened at a Jordanian bank?
2. **The Idea (1 min):** Architecture diagram and the four questions the guard asks.
3. **Live Demo (3 min):**
   1. Mock bank runs normal traffic on the dashboard.
   2. Run the attack with the guard off: loss counter climbs rapidly.
   3. Re-run the attack with the guard on: immediate block, then channel freeze, with a clear reason for every decision.
4. **The Numbers (1 min):** Table of the 12 scenarios and the 4 metrics.
5. **Sector Value (1 min):** Drops in front of any existing payment gateway without modifying it, supporting the Central Bank's direction toward "smarter supervision" and sector cyber resilience.

**Expected Judge Questions and Answers**

- **What if the guard itself is compromised?** It runs with a separate identity and privileges, holds no signing keys, and changing its policies requires two people.
- **Doesn't it slow down payments?** We show the latency measured with Locust.
- **Doesn't it annoy staff with holds?** We show the false-positive rate on a normal day.
- **How is it different from fraud detection systems?** Fraud detection protects against a deceived customer; Flow Guard protects against an internally compromised system.

Record a backup video for the live demo.

## Roles, Risks, and Limitations

The team has 4 to 5 people, and each role owns an independent slice of code so everyone can work in parallel.

| Role | Responsibility | Files | Member |
| --- | --- | --- | --- |
| Team lead & security | Policies, provenance, attack scenarios | `provenance.py`, `policies.yaml`, `simulator/attacks` | Thaer |
| Mock bank | Services, events, and `docker-compose.yml` | `bank/` |  |
| Guard logic | State machine, circuit breaker, audit log | `guard/` |  |
| AI | Normal simulator and anomaly models | `guard/anomaly`, `simulator/normal_day.py` |  |
| UI & demo | Dashboard, tests, slides, video | `dashboard/`, `tests/` |  |

**Risks and Mitigations**

| Risk | Mitigation |
| --- | --- |
| Project scope exceeds time | Prioritize provenance, state machine, and circuit breaker — they suffice to stop the Binance scenario. Models and extras come after |
| Judges see the mock bank as too simple | Explain that the guard is bank-agnostic and policies change via YAML without code changes |
| Suspiciously perfect numbers | Report false positives honestly and state clearly that the data is simulated |
| Live demo failure | Everything runs locally offline, with a backup video |

**Limitations (Stated Honestly During the Pitch)**

- The guard does not prevent the initial breach. Social engineering and compromised endpoints require awareness and endpoint protection. Its role is turning a breach from a catastrophe into a contained incident.
- If a maker and checker collude together, the chain passes logically, leaving only the AI model and circuit breaker.
- The guard itself is a high-value target, so it must run with infrastructure and privileges separated from the systems it monitors.

**Pre-Bootcamp Readiness Checklist**

- [ ] Roles assigned across the team
- [ ] GitHub repository and `docker compose` working on every machine
- [ ] One payment completes end-to-end from creation to settlement
- [ ] Binance attack scenario succeeds without the guard
- [ ] Guard stops it via provenance and state machine
- [ ] 3 mini-challenge slides and one full rehearsal completed

## Sources

- [SOCRadar: How the Binance Hack (October 2026) Unfolded](https://socradar.io/blog/binance-hack-6-3b-hot-wallet-theft/)
- [Binance Square: Binance statement on the security incident](https://www.binance.com/square/post/384314395829022)
- [BleepingComputer: Binance probes potential $5.8 billion crypto-theft hack](https://bleepingcomputer.com/news/security/binance-probes-potential-58-billion-crypto-theft-hack)
