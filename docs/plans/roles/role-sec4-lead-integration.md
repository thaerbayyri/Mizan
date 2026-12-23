# Agent Role Card: `SEC-4` (Lead Architect, Bank Services, Guard API, Red Team & Integration)

> **Human orchestrator:** `thaer` · **Scope:** Architecture and contracts, core bank services, baseline attack, guard API and decision engine, reason codes, integration review, red team, and live demo.
> **Master guide:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md) · **Original source:** [`plan/thaer-tasks/TASKS.md`](../../../plan/thaer-tasks/TASKS.md)

---

## 1. Files Owned by This Role (Unified & Updated List)

**Existing files `[STUB]` or `[DONE]`:**
- `bank/payments_svc.py`, `bank/approvals_svc.py`, `bank/limits_svc.py` `[STUB]`
- `bank/common/{clients,config,clock}.py` `[STUB]`, `bank/common/contracts.py` `[DONE — frozen]`
- `guard/api.py`, `guard/decision.py`, `guard/reasons.py` `[STUB]`
- `guard/Dockerfile`, `bank/Dockerfile` `[DONE base]`
- `simulator/attacks/binance_replay.py`, `simulator/attacks/rogue/Dockerfile` `[STUB / DONE base]`
- `scripts/run_baseline.py`, `scripts/run_guarded.py`, `scripts/report.py` `[STUB]`
- `docs/CONTRACTS.md` `[DONE — frozen]`, `docs/GATES.md` `[CREATED]`

**New files required by `P*.md` tasks `[CREATE]`:**
- `guard/policies.yaml` (**missing — first action in `Phase 0`!**)
- `bank/common/bus.py`, `bank/common/db.py`, `bank/common/service_base.py`, `bank/recorder.py`
- `guard/token.py` (`P2-E` — mint/verify signing tokens; coordinate signature helper with `SEC-2`)
- `simulator/attacks/rogue/attacker.py`
- `scripts/run_all_scenarios.py`, `scripts/demo.py`
- `tests/integration/test_e2e_payment.py`, `tests/integration/test_baseline_attack.py`, `tests/integration/test_guard_flow.py`
- `tests/unit/test_decision.py`, `tests/unit/test_reasons.py`, `tests/redteam/*.py`
- `docs/RED_TEAM.md`, `docs/DEMO.md`, `results/*`

**Shared-file entries `[ENTRY]`:**
- `docker-compose.yml`: `payments_svc`, `approvals_svc`, `limits_svc`, `guard` (`guard_internal` **only**), and `attack` profile (`rogue`).
- `Makefile`: `baseline`, `guarded`, `report`, `demo` (and approving other roles' targets).

**Forbidden `[FORBIDDEN]`:** `bank/payroll_svc.py`, `bank/signer_gateway.py`, `bank/common/{signing,events,canonical}.py`, `guard/{state_machine,policies,idempotency,provenance,attestor,circuit_breaker,sensitive_ops,review,api_review,audit_log}.py`, `guard/anomaly/*`, `infra/certs/*`, `infra/keys/*`, `infra/nginx/*`, `infra/sql/*`, `dashboard/*`, `simulator/{normal_day,offline_generator,seed_data,common,distributions}.py`, `simulator/attacks/scenarios.py`.

---

## 2. Task Sequence (In Order)

| Phase | Task | Title | Branch | Depends On | Status | Prompt File |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | `P0-A` | Repo skeleton (M0) | `main` | None | ✅ Done (missing `policies.yaml`) | [`P0-A`](../../../plan/tasks/phase0/P0-A_SEC-4_repo-skeleton.md) |
| 0 | `P0-B` | Shared contracts file | `sec4/contracts` | `P0-A` | ✅ Done | [`P0-B`](../../../plan/tasks/phase0/P0-B_SEC-4_contracts.md) |
| 0 | Pre-wave | Create `guard/policies.yaml` from `SPEC.md` §5.10 | `sec4/policies-yaml` | `P0-A` | ⏳ **Start here** | [`SPEC.md`](../../SPEC.md) §5.10 |
| 1 | `P1-A` | Bank services & event recorder (M1) | `sec4/bank` | `G0` (`P0-D`, `P0-E`) | ⏳ | [`P1-A`](../../../plan/tasks/phase1/P1-A_SEC-4_bank-services.md) |
| 2 | `P2-A` | Rogue container & attack baseline | `sec4/attack` | `G1` | ⏳ | [`P2-A`](../../../plan/tasks/phase2/P2-A_SEC-4_rogue-baseline.md) |
| 2 | `P2-E` | Guard API & decision engine (`reasons.py`, `token.py`) | `sec4/guard-api` | `P2-B`, `P2-C`, `P1-D`, `P1-E`, `P0-H` | ⏳ | [`P2-E`](../../../plan/tasks/phase2/P2-E_SEC-4_guard-api-decision.md) |
| 3 | `P3-F` | Integration review & `G3` closure | `sec4/integration` | `P3-B`, `P3-D` | ⏳ | [`P3-F`](../../../plan/tasks/phase3/P3-F_SEC-4_integration-review.md) |
| 4 | `P4-A` | Guarded attack & `results/metrics.md` report | `sec4/report` | `G3` | ⏳ | [`P4-A`](../../../plan/tasks/phase4/P4-A_SEC-4_guarded-report.md) |
| 4 | `P4-B` | Red-team attempts (`docs/RED_TEAM.md`) | `sec4/red-team` | `G3` | ⏳ | [`P4-B`](../../../plan/tasks/phase4/P4-B_SEC-4_red-team.md) |
| 5 | `P5-A` | Demo script & `make demo` command | `sec4/demo` | `G4` | ⏳ | [`P5-A`](../../../plan/tasks/phase5/P5-A_SEC-4_demo.md) |

---

## 3. Handoffs & Interfaces with Other Roles

- **Receives from:** `SEC-2` (`signing.py`, `state_machine.py`, `policies.py`, `idempotency.py`), `SEC-1` (`provenance.py`, `guard_nginx`, `signer_nginx`), `SEC-3` (`init.sql`, `audit_log.py`, `circuit_breaker.py`, `api_review.py`), `AI-3` (`anomaly.score`, `ai_eval.md`).
- **Delivers to:**
  - `SEC-2`: `bank/common/service_base.py` (`P1-B`).
  - `SEC-1`: `guard/token.py` + `X-Guard-Token` (`P2-D`).
  - `SEC-3`: `guard/api.py` + `include_router` (`P2-F`).
  - `AI-1`: `GET /decisions?since=` (`P2-J`) and `P5-A` (`P5-B`).
  - `AI-3`: `results/metrics.md` (`P4-E`).

---

## 4. Role-Specific Notes for `SEC-4`

1. **`guard/reasons.py`:** Includes the 14 codes from `CONTRACTS.md` §6, and once approved by `thaer`, also the 4 extra codes (`UNAUTHORIZED_EMITTER`, `DUAL_APPROVAL_MISSING`, `CHAIN_MISMATCH`, `OP_NOT_ALLOWED`). Add an automated test confirming every code used in `guard/` has Arabic and English text.
2. **Isolate `guard`:** Keep the guard on `guard_internal` only. Never attach it to `bank_net`, and never give it bank signing keys.
3. **Decision order (`SPEC.md` §5.8):** `provenance → state_machine → idempotency → circuit_breaker → sensitive_ops → anomaly.score`, then `audit_log.append` **before** returning the response.
4. **`approvals_svc` note:** Does not enforce maker≠checker itself (intentionally, so the guard proves it catches the violation).

---

## 5. Quick Agent Launch Template

```text
Role: SEC-4 (Lead, Bank Core, Guard API, Red Team, Integration, Demo)
Instructor: docs/plans/AI_AGENT_INSTRUCTOR.md
Role spec: docs/plans/roles/role-sec4-lead-integration.md
Task: [TASK_ID] — read plan/tasks/phase[N]/[TASK_FILE].md and docs/plans/phases/phase-[N]-*.md
Branch: [BRANCH]
Follow Plan -> wait for "go" -> Implement -> Ruff & Verify -> Final Report.
```
