# Mizan (Flow Guard) · Solo Build Plan (`thaer` + AI Agents)

> **Operating model:** One human developer (**`thaer`** — orchestrator, reviewer, and decision-maker) managing **7 AI agent roles** (`SEC-4`, `SEC-1`, `SEC-2`, `SEC-3`, `AI-1`, `AI-2`, `AI-3`) across **6 phases** (`P0` → `P5`) and **40 tasks** (`P0-A` … `P5-B`).

---

## 1. Project Summary

**Flow Guard / Mizan** is an independent service in front of a bank's signing gateway that responds to `POST /authorize` with one of four decisions: `ALLOW | HOLD | BLOCK | FREEZE`.

**The four questions:**
1. Did the payment pass through every required step in the right order? (`state_machine`)
2. Did the request come from a known service and an approved container image? (`mTLS + attestor + provenance`)
3. Are velocity and volume within normal limits? (`circuit_breaker`)
4. Does this sequence and behavior look familiar compared to history? (`Markov + IsolationForest` — adds `HOLD` only, never blocks alone)

**Target success metrics (`results/metrics.md`):**
| Metric | Target |
| --- | --- |
| Amount stolen before stop | Less than `1%` of the unguarded baseline |
| Detection time | Less than `5s` |
| False positives on a normal day (`day_14`) | Less than `0.5%` |
| Added latency (`p95` for `/authorize`) | Less than `50ms` (`anomaly.score` budget under `10ms`) |

---

## 2. Current Repository State (`main` @ `09fd427`)

| Item | Status | Details |
| --- | --- | --- |
| `P0-A` (Repo skeleton) | ✅ Done (except `policies.yaml`) | Full tree, `pyproject.toml`, `Makefile`, CI, `docker-compose.yml` with placeholders |
| `P0-B` (Frozen contracts) | ✅ Done | [`docs/CONTRACTS.md`](../CONTRACTS.md), [`bank/common/contracts.py`](../../bank/common/contracts.py), `tests/unit/test_contracts.py` |
| Starter Docker bundle | ✅ Done | 4 Dockerfiles, pinned `requirements-*.txt`, `infra/docker/placeholder.py`, [`docs/SETUP.md`](../SETUP.md) |
| Business logic (all modules) | ⏳ Stubs (one line) | `bank/`, `guard/`, `guard/anomaly/`, `simulator/`, `scripts/`, `dashboard/`, `infra/keys/gen_keys.py`, `infra/sql/init.sql`, `tests/load/locustfile.py` |
| Working `Makefile` targets | ✅ Ready | `setup`, `env`, `build`, `prefetch`, `up`, `ps`, `attack-up`, `down`, `logs`, `test`, `test-int`, `lint`, `fmt` |
| Unimplemented `Makefile` targets | ⏳ exit 1 | `train`, `sim`, `baseline`, `guarded`, `demo`, `bench`, `report`, `verify-audit` |

---

## 3. Quick Navigation

### Unified Agent Instruction File
- **[`AI_AGENT_INSTRUCTOR.md`](AI_AGENT_INSTRUCTOR.md)** — Master paste-ready guide for any agent (Claude Code, Codex, Gemini CLI, Cursor, Copilot, Antigravity).
- **[`../GATES.md`](../GATES.md)** — Phase gate checklist (`G0` → `G4`).

### Phase Plans (`phases/`)
| Phase | Goal | Gate | Waves | File |
| --- | --- | --- | --- | --- |
| **Phase 0** | Shared foundation (`P0-A`…`P0-H`) + create `guard/policies.yaml` | G0 | Pre-wave + Wave 1 | [`phases/phase-0-foundation.md`](phases/phase-0-foundation.md) |
| **Phase 1** | Mock bank, data, and initial models (`P1-A`…`P1-H`) | G1 | Wave 1 → Wave 2 | [`phases/phase-1-bank-and-data.md`](phases/phase-1-bank-and-data.md) |
| **Phase 2** | Attack and deterministic guard (`P2-A`…`P2-H`, `P2-J`; no `P2-I`) | G2 | Wave 1 → 2 → 3 | [`phases/phase-2-attack-and-deterministic-guard.md`](phases/phase-2-attack-and-deterministic-guard.md) |
| **Phase 3** | AI integration and dynamic thresholds (`P3-A`…`P3-F`) | G3 | Wave 1 → 2 → 3 | [`phases/phase-3-ai-integration.md`](phases/phase-3-ai-integration.md) |
| **Phase 4** | Full verification, numbers, and clean run (`P4-A`…`P4-G`) | G4 | Wave 1 → Wave 2 | [`phases/phase-4-verification-and-numbers.md`](phases/phase-4-verification-and-numbers.md) |
| **Phase 5** | Live demo and backup video (`P5-A`…`P5-B`) | — | Wave 1 → Wave 2 | [`phases/phase-5-demo.md`](phases/phase-5-demo.md) |

### Agent Role Cards (`roles/`)
| Role | Main Responsibility | Tasks | File |
| --- | --- | --- | --- |
| **`SEC-4`** | Lead architect, bank services, guard API & decision, red team, integration, demo | P0-A*, P0-B*, P1-A, P2-A, P2-E, P3-F, P4-A, P4-B, P5-A | [`roles/role-sec4-lead-integration.md`](roles/role-sec4-lead-integration.md) |
| **`SEC-1`** | Certs, signing gateway (legacy/guarded), nginx mTLS, `attestor`, `provenance`, architecture docs | P0-C, P1-C, P2-C, P2-D, P4-F | [`roles/role-sec1-provenance.md`](roles/role-sec1-provenance.md) |
| **`SEC-2`** | Ed25519 keys, canonical signing, payroll, policies, state machine, replay prevention, policy docs | P0-D, P1-B, P2-B, P4-F | [`roles/role-sec2-state-machine.md`](roles/role-sec2-state-machine.md) |
| **`SEC-3`** | DB schema, hash-chained audit log, circuit breaker (static/dynamic), sensitive ops, review, Locust | P0-E, P1-D, P1-E, P2-F, P3-D, P4-C | [`roles/role-sec3-containment.md`](roles/role-sec3-containment.md) |
| **`AI-1`** | Seed data, 14-day generator, live traffic, days 6 & 9 data, Streamlit RTL dashboard, video | P0-F, P1-F, P2-J, P3-E, P4-D, P5-B | [`roles/role-ai1-data-dashboard.md`](roles/role-ai1-data-dashboard.md) |
| **`AI-2`** | Manual event sample, event tokens, Markov model (v1/real/final), clean-machine run | P0-G, P1-G, P2-G, P3-A, P4-G | [`roles/role-ai2-markov.md`](roles/role-ai2-markov.md) |
| **`AI-3`** | Anomaly interface & `stub`, features, IsolationForest, `baselines.json`, fusion & thresholds, eval & numbers consistency | P0-H, P1-H, P2-H, P3-B, P3-C, P4-E | [`roles/role-ai3-iforest-eval.md`](roles/role-ai3-iforest-eval.md) |

*(\* Completed on `main`, except `guard/policies.yaml` must be created before closing `G0`.)*

---

## 4. Overview Diagram & Critical Path

```mermaid
flowchart LR
    P0["Phase 0: Foundation (G0)"] --> P1["Phase 1: Mock Bank & Data (G1)"]
    P1 --> P2["Phase 2: Attack & Deterministic Guard (G2)"]
    P2 --> P3["Phase 3: AI Integration (G3)"]
    P3 --> P4["Phase 4: Full Verification & Numbers (G4)"]
    P4 --> P5["Phase 5: Live Demo & Video"]

    subgraph Parallel["7 AI Agent Role Lanes (thaer Orchestrates)"]
        direction TB
        S4["SEC-4: Lead / Bank / Guard API / Red Team"]
        S1["SEC-1: Certs / mTLS / Signer / Provenance"]
        S2["SEC-2: Signing / Payroll / State Machine"]
        S3["SEC-3: DB / Audit / Breaker / Locust"]
        A1["AI-1: Seed / Generator / Dashboard / Video"]
        A2["AI-2: Markov / Clean Run"]
        A3["AI-3: IForest / Baselines / Eval"]
    end
```

**Critical Path:**
```text
P0-B (done) -> P0-F (AI-1 seed) -> P1-F (AI-1 14-day parquet)
            -> P2-G (AI-2 Markov) + P2-H (AI-3 IForest & baselines)
            -> P3-A (AI-2 final) -> P3-B (AI-3 combined + thresholds)
            -> P3-C (eval) + P3-F (integration G3)
            -> P4-A (guarded report) -> P4-E (numbers consistency) -> G4
            -> P5-A (demo) -> P5-B (backup video)
```

---

## 5. How `thaer` Runs Agents in Parallel Without Conflicts

### Mode A: Simple Sequential (One Branch at a Time)
Good when starting out or for small tasks:
```powershell
git checkout main && git pull
git checkout -b <branch>
# Paste the launcher prompt from docs/plans/AI_AGENT_INSTRUCTOR.md
# Review the agent's plan -> reply go -> review tests -> merge to main
```

### Mode B: True Parallelism (`git worktree` — Recommended for Waves!)
Each agent works in an isolated folder and its own branch, so 2–4 agents can work at once without touching each other's files:
```powershell
git worktree add ../mizan-sec1 -b sec1/certs main
git worktree add ../mizan-sec2 -b sec2/signing main
git worktree add ../mizan-ai1  -b ai1/seed main
# After merging to main:
git worktree remove ../mizan-sec1
```

### Shared-File Rule (Never Edit Concurrently!)
Never let two concurrent agents edit any file in this list:
- `docker-compose.yml` (edit one service entry at a time sequentially or at merge)
- `Makefile` (`train`, `bench`, `prefetch`, `demo` targets are added at merge via `SEC-4` or with `thaer`'s approval)
- `guard/reasons.py` (owned by `SEC-4`; other roles only list required codes)
- `guard/api.py` (owned by `SEC-4`; e.g. `include_router` line for `guard/api_review.py` from `SEC-3`)
- `docs/CONTRACTS.md` and `bank/common/contracts.py` (frozen — only edited with explicit decision from `thaer`)

---

## 6. Discrepancies & Gaps Found in the Repo and Their Resolution

| # | Issue | Where Found | Approved Resolution for Solo Mode (`thaer`) |
| --- | --- | --- | --- |
| 1 | **`guard/policies.yaml` missing** | Not on disk or in git despite being referenced in `AGENTS.md` and `tests/conftest.py` | First action in `Phase 0`: `SEC-4` creates it verbatim from [`docs/SPEC.md`](../SPEC.md) §5.10 |
| 2 | **`docs/GATES.md` missing** | Referenced in `P3-F`, `P4-F`, `P5-A` | Created at [`docs/GATES.md`](../GATES.md) |
| 3 | **4 reason codes outside `CONTRACTS.md` §6** | `UNAUTHORIZED_EMITTER`, `DUAL_APPROVAL_MISSING`, `CHAIN_MISMATCH` (`P2-B`), and `OP_NOT_ALLOWED` (`P2-C`) | Recommended decision for `thaer`: approve adding them to `guard/reasons.py` and updating `docs/CONTRACTS.md` §6 at `P2-E` |
| 4 | **Missing files in old `ROLE_PROMPT.md`** | Files required in `P*.md` were missing from `plan/*-tasks/ROLE_PROMPT.md` | Full lists unified in `docs/plans/roles/*.md` |
| 5 | **Model path conflict** | `SPEC.md` and `.gitignore` use `guard/anomaly/models/` while `TEAM_TASKS.md` mentions `models/` | Standardize on **`guard/anomaly/models/`** everywhere |
| 6 | **18 missing stub files** | `bank/common/{canonical,bus,db,service_base}.py`, `bank/recorder.py`, `guard/{idempotency,review,api_review,token}.py`, `guard/anomaly/{tokens,combined,evaluate,baselines,train_markov,train_iforest}.py`, `infra/certs/gen_certs.sh`, `infra/sql/roles.sql`, `simulator/{seed_data,common,distributions}.py` | Marked `[CREATE]` inside each role card so the agent creates them confidently |
| 7 | **`dashboard` port in Docker** | `docker-compose.yml` uses `8501:8000` for the placeholder while Streamlit listens on `8501` | Explicitly noted in `P2-J` and `role-ai1-data-dashboard.md` to update port and healthcheck to `/_stcore/health` |
| 8 | **Numbering skip in Phase 2** | No task `P2-I` (sequence is `P2-A`…`P2-H` then `P2-J`; total 40 tasks) | Explicitly noted in `phase-2-attack-and-deterministic-guard.md` |
| 9 | **Windows / PowerShell compatibility** | `gen_certs.sh` and `clean_run.sh` require `bash` (Git Bash or WSL), and `make` is optional | Every plan documents equivalent PowerShell + `docker compose` commands |

---

## 7. Optional Note for Updating `AGENTS.md` Later

We left [`AGENTS.md`](../../AGENTS.md) untouched in this step as agreed. Later, if you wish, you can update just two lines in it:
- Replace the reference to "5 people covering 7 tracks" with "solo orchestrator (`thaer`) commanding 7 specialized AI agent roles (`docs/plans/README.md`)".
- Fix the status of `guard/policies.yaml` after creating it, and point agents to read `docs/plans/AI_AGENT_INSTRUCTOR.md`.
