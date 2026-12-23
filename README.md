# Mizan · Flow Guard

An independent service that stands in front of a bank's signing or settlement gateway and allows a financial operation to execute only if it passed through every legitimate step in the right order, came from a trusted source, and stayed within reasonable velocity limits.

The idea is inspired by the October 29, 2026 Binance heist, where the attacker did not steal the signing keys but instead caused the signing system to sign requests that bypassed the approval workflow — the same pattern as the 2016 Bangladesh Bank heist.

> This project is a prototype running locally via `docker compose`, using synthetic data only, with no internet required during the demo.

---

## Quickstart

> **Full guide for installation, Docker, and troubleshooting: [`docs/SETUP.md`](docs/SETUP.md).** Read it before your first run.

```bash
cp .env.example .env     # local-only settings
make setup               # creates infra/secrets, runs cert/key scripts when present
make up                  # redis + postgres (more services are added per phase)
make test                # pytest -m "not integration"
make lint                # ruff check + format check
```

### Docker

```bash
make up          # build images and start the full stack (13 services, all healthy)
make ps          # status of every container
make attack-up   # start the rogue container (profile attack)
make down        # stop everything (volumes are kept)
```

| Service | URL from the host |
| --- | --- |
| payments_svc | http://localhost:8001/health |
| guard (via guard_nginx) | http://localhost:8443/health |
| dashboard | http://localhost:8501/health |
| redis / postgres | localhost:6379 / localhost:5432 |

Every app currently answers `/health` from a placeholder; owners replace it with the real service. The guard is reachable only through `guard_nginx`.

Requires Python 3.11 and Docker. Install dev deps with `pip install -e ".[dev]"`.

---

## 1. Project Plan

### The Four Questions the Guard Asks

1. Did the operation pass through every step in the right order?
2. Did the request come from a known service running an approved code image?
3. Are the velocity and volume within normal bounds?
4. Does this sequence look familiar compared to historical behavior?

A single "no" is enough to block or hold for review. Possible decisions: **ALLOW**, **HOLD** (for human review), **BLOCK**, and **FREEZE** (channel/global).

### The Six Controls

| # | Control | Description |
| --- | --- | --- |
| 1 | State Machine | CREATED → VALIDATED → APPROVED → LIMIT_CHECKED → SIGN_REQUESTED → SIGNED → SETTLED, with Maker/Checker separation and duplicate-sign prevention |
| 2 | Provenance Verification | Service identity via mTLS + container image digest + allowed ops per service |
| 3 | Circuit Breaker | Sliding windows for count and sum per account and channel, with progressive freezing |
| 4 | Sensitive Operations | Permission grants, limit changes, new high-value beneficiary: always human review |
| 5 | AI Anomaly Detection | Markov for sequences + Isolation Forest for volume/rhythm. Adds risk (HOLD-only); never blocks alone |
| 6 | Audit Log | Hash-chained log where any modification or deletion breaks the chain |

### Tech Stack

Python 3.11 + FastAPI · Redis Streams · PostgreSQL/SQLite · mTLS + Ed25519 · scikit-learn + numpy · Streamlit · pytest + Locust · Docker Compose.

### Implementation Phases and Gates

| Phase | Goal | Target Date | Gate |
| --- | --- | --- | --- |
| 0 | Shared foundation: repo skeleton, contracts, certs, keys, schema, seed data | Nov 21 08:30–12:00 | G0 |
| 1 | Mock bank and data: services, legacy signer, audit log, generator, v1 models | Nov 21 12:00–22:00 | G1 |
| 2 | Attack and deterministic guard: rogue container, state machine, mTLS, `/authorize`, model training | Nov 21 night – Nov 22 14:00 | G2 |
| 3 | AI integration: final Markov, threshold tuning, dynamic limits, integration review | Nov 22 14:00–23:00 | G3 |
| 4 | Full verification and numbers: guarded attack, red team, Locust, dashboard, docs, clean-machine run | Nov 23 | G4 |
| 5 | Demo: demo script, `make demo`, backup video | Nov 24 | — |

Phase II (enhancements) Nov 29–30: policy tuning and optional additions (Cosign, OPA, LLM decision explanations).

### Success Criteria

12 automated pytest scenarios (from the Binance-style replay to audit-log tampering), plus these target metrics:

| Metric | Target |
| --- | --- |
| Amount stolen before stop | Less than 1% of unguarded baseline |
| Detection time | Less than 5 seconds |
| False positive rate on a normal day | Less than 0.5% |
| Added latency (p95 for `/authorize`) | Less than 50 ms |

### Limitations of the Concept

- Does not prevent the initial breach — turns it from a catastrophe into a contained incident.
- Collusion between maker and checker passes deterministic workflow checks, leaving anomaly models and the circuit breaker as the remaining defenses.
- The guard is a high-value target, so it runs with a separate identity/permissions and holds no bank signing keys.

---

## 2. File Layout

### Target Code Structure

```text
flow-guard/
├── bank/                  # Mock bank (payments, approvals, limits, payroll, signer_gateway)
├── guard/                 # Guard (api, state_machine, provenance, circuit_breaker,
│   │                      #        sensitive_ops, audit_log, policies.yaml)
│   └── anomaly/           # Markov + Isolation Forest
├── simulator/             # normal_day.py + attacks/
├── dashboard/app.py       # Streamlit
├── tests/
├── docker-compose.yml
└── README.md
```

### Repository Contents

```text
Mizan/
├── README.md, AGENTS.md, CLAUDE.md                    # Overview and agent instructions
├── plan/                                              # Plan and tasks
│   ├── project-plan.md / .docx                        # Full plan (concept, architecture, scenarios, demo)
│   └── tasks/                                         # Tasks and prompts
│       ├── README.md                                  # Task index by member and by phase
│       ├── detailed-task-distribution.md              # Task assignments, deliverables, and deadlines
│       ├── agent-prompts-by-phase-and-member.md       # All prompts in one file
│       ├── flow-guard-claude-code-prompt.md           # Core project prompt for coding agents
│       ├── flow-guard-tasks.zip                       # Zipped copy of the tasks folder
│       ├── phase0/   P0-A … P0-H                      # Shared foundation
│       ├── phase1/   P1-A … P1-H                      # Mock bank and data
│       ├── phase2/   P2-A … P2-J                      # Attack and deterministic guard
│       ├── phase3/   P3-A … P3-F                      # AI integration
│       ├── phase4/   P4-A … P4-G                      # Verification and numbers
│       └── phase5/   P5-A … P5-B                      # Demo
├── docs/                                              # SPEC, CONTRACTS, TEAM_TASKS, BUILD_SEQUENCE
└── bank/ guard/ simulator/ infra/ scripts/ dashboard/ tests/   # Code
```

### Task File Structure (Team Prompts)

File name: `P{phase}-{letter}_{member}_{task-slug}.md`, e.g., `P2-E_SEC-4_guard-api-decision.md`. Each file contains:

1. Title and responsible member.
2. Prerequisites (dependencies).
3. Implementation steps.
4. Complete copy-paste prompt for coding agents (Claude Code).
5. Verification commands.
6. Downstream dependents waiting on this task.

**Workflow rule:** Execute your tasks in the order listed under your name, and do not start a task before its dependencies are merged into `main`. Full index in [`plan/tasks/README.md`](plan/tasks/README.md).

---

## 3. Team Roles

Seven tracks, each owning an independent slice of the codebase so everyone can work in parallel.

| Member | Role | Responsibility | Tasks |
| --- | --- | --- | --- |
| **SEC-4** · thaer (Thaer) | Team Lead, Red Team & Integration | Repo skeleton and contracts, bank services, attack scenarios, `/authorize` API and decision logic, merge review, red teaming, demo script and `make demo` | P0-A, P0-B, P1-A, P2-A, P2-E, P3-F, P4-A, P4-B, P5-A |
| **SEC-1** · omar | Provenance & Identity | Local certs, signing gateway (legacy & guarded), mTLS & provenance, docs | P0-C, P1-C, P2-C, P2-D, P4-F |
| **SEC-2** · omar | Approval Chain Integrity | Ed25519 signing and keys, payroll service, policies, state machine and idempotency, docs | P0-D, P1-B, P2-B, P4-F |
| **SEC-3** · obaida | Containment & Audit | Database schema, hash-chained audit log, circuit breaker (static then dynamic), sensitive ops, Locust benchmarking | P0-E, P1-D, P1-E, P2-F, P3-D, P4-C |
| **AI-1** · tema | Data, Simulation & Dashboard | Bank seed data, offline day generator, Streamlit dashboard, scenario 6 & 9 attack data, backup video recording | P0-F, P1-F, P2-J, P3-E, P4-D, P5-B |
| **AI-2** · jodi | Sequence Model (Markov) | Sample event fixture, event tokenization and Markov v1, training on full data, final delivery, clean-machine offline run | P0-G, P1-G, P2-G, P3-A, P4-G |
| **AI-3** · jodi | Isolation Forest & Evaluation | Model interface and stub, features and v1 model, baselines file, combined model and threshold tuning, evaluation of scenarios 6/9/10, numbers consistency | P0-H, P1-H, P2-H, P3-B, P3-C, P4-E |

### People and Task Folders

Each person has a `plan/<name>-tasks/` folder containing `ROLE_PROMPT.md` (role prompt) and `TASKS.md` (ordered tasks, branches, and dependencies).

| Person | Focus | Tracks | Folder |
| --- | --- | --- | --- |
| thaer | Cybersecurity, Team Lead | SEC-4 | [`plan/thaer-tasks/`](plan/thaer-tasks/TASKS.md) |
| omar | Cybersecurity | SEC-1, SEC-2 | [`plan/omar-tasks/`](plan/omar-tasks/TASKS.md) |
| obaida | Computer Science (Software Engineering) | SEC-3 | [`plan/obaida-tasks/`](plan/obaida-tasks/TASKS.md) |
| jodi | Artificial Intelligence | AI-2, AI-3 | [`plan/jodi-tasks/`](plan/jodi-tasks/TASKS.md) |
| tema | Computer Science + AI support | AI-1 (+ assisting jodi) | [`plan/tema-tasks/`](plan/tema-tasks/TASKS.md) |

### Cross-Member Handoffs

| Deliverable | From | To | Due |
| --- | --- | --- | --- |
| `registry.json` and certs | SEC-1, SEC-2 | Everyone | Nov 21 noon |
| `data/sim/*.parquet` | AI-1 | AI-2, AI-3 | Nov 21 evening |
| Guard with mTLS and state machine | SEC-1, SEC-2 | SEC-4 | Nov 22 morning |
| `markov.py` | AI-2 | AI-3 | Nov 22 noon |
| `baselines.json` | AI-3 | SEC-3 | Nov 22 noon |
| Real `anomaly.score` replacing stub | AI-3 | Guard decision logic | Nov 22 evening |
| `ai_eval.md` | AI-3 | SEC-4 | Nov 23 |

---

## 4. How to Change Policy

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

## 5. Limitations

- This prototype uses **synthetic simulated data** (`seed=42`) and does not reflect real banking data.
- It does not prevent an initial breach involving colluding maker and checker accounts; instead, anomaly models and the circuit breaker raise risk and contain the blast radius.
- Redis Streams provides lower durability than production brokers like Kafka, and `guard/policies.yaml` should be mounted `:ro` in production (documented in [`docs/RED_TEAM.md`](docs/RED_TEAM.md)).
- Under Docker Desktop on Windows, `/authorize` `p95` exceeds the `50 ms` target under concurrency due to a single `uvicorn` worker and synchronous `sklearn` execution (documented in [`docs/PERF.md`](docs/PERF.md)).

---

## Sources

- [SOCRadar: How the Binance Hack (October 2026) Unfolded](https://socradar.io/blog/binance-hack-6-3b-hot-wallet-theft/)
- [BleepingComputer: Binance probes potential $5.8 billion crypto-theft hack](https://bleepingcomputer.com/news/security/binance-probes-potential-58-billion-crypto-theft-hack)
