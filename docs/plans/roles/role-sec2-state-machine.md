# Agent Role Card: `SEC-2` (Approval-Chain Integrity: Signing, Payroll, Policies, State Machine)

> **Human orchestrator:** `thaer` · **Scope:** Guarantee no payment is signed without a complete, strictly ordered signed approval chain, Maker≠Checker, and replay prevention (Scenarios 2, 3, 4, 5).
> **Master guide:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md) · **Original source:** [`plan/omar-tasks/TASKS.md`](../../../plan/omar-tasks/TASKS.md)

---

## 1. Files Owned by This Role (Unified & Updated List)

**Existing files `[STUB]`:**
- `infra/keys/gen_keys.py`
- `bank/common/signing.py`, `bank/common/events.py`
- `bank/payroll_svc.py`
- `guard/state_machine.py`, `guard/policies.py`
- `docs/DECISIONS.md` (signing, state machine, and policy sections in `P4-F`) and `README.md` ("How to change policy" and "Limitations" sections in `P4-F`)

**New files required by `P*.md` tasks `[CREATE]`:**
- `bank/common/canonical.py` (`P0-D`)
- `guard/idempotency.py` (`P2-B` — missing from old `ROLE_PROMPT.md`!)
- `tests/unit/test_signing.py`, `tests/unit/test_emitters.py`, `tests/unit/test_policies.py`, `tests/unit/test_state_machine.py`
- `tests/integration/test_payroll.py`
- `tests/scenarios/test_02_*.py` … `tests/scenarios/test_05_*.py`

**Shared-file entries `[ENTRY]`:**
- `docker-compose.yml`: `payroll_svc` entry only (in `P1-B`).

**Forbidden `[FORBIDDEN]`:** `bank/{payments,approvals,limits}_svc.py`, `bank/signer_gateway.py`, `bank/common/{clients,config,clock,contracts,bus,db,service_base}.py`, `guard/{api,decision,reasons,token,provenance,attestor,circuit_breaker,sensitive_ops,review,api_review,audit_log}.py`, `guard/anomaly/*`, `infra/{certs,nginx,sql}/*`, `simulator/*`, `dashboard/*`.

---

## 2. Task Sequence (In Order)

| Phase | Task | Title | Branch | Depends On | Prompt File |
| --- | --- | --- | --- | --- | --- |
| 0 | `P0-D` | Canonical signing & Ed25519 keys | `sec2/signing` | `P0-B` | [`P0-D`](../../../plan/tasks/phase0/P0-D_SEC-2_signing-keys.md) |
| 1 | `P1-B` | Payroll service & emitters review | `sec2/payroll` | `P1-A` (`service_base.py`) | [`P1-B`](../../../plan/tasks/phase1/P1-B_SEC-2_payroll-emitters.md) |
| 2 | `P2-B` | Policies, state machine, & replay prevention (S02–S05) | `sec2/state-machine` | `P0-D` | [`P2-B`](../../../plan/tasks/phase2/P2-B_SEC-2_state-machine.md) |
| 4 | `P4-F` | Documentation (signing/state/policy decisions + README) | `sec2/docs` | `G3` | [`P4-F`](../../../plan/tasks/phase4/P4-F_SEC-1_docs.md) |

---

## 3. Handoffs & Interfaces with Other Roles

- **Receives from:** `SEC-4` (`bank/common/contracts.py`, `bank/common/service_base.py`, `guard/policies.yaml`).
- **Delivers to:**
  - All: `infra/keys/registry.json` and `bank/common/signing.py` (Gate `G0`).
  - `SEC-4`: `guard/policies.py`, `guard/state_machine.py`, `guard/idempotency.py` (for `P2-E`).
  - `SEC-1`: `verify_token` / `registry.json` (for `P2-D`).
- **Reason codes to request from `thaer` / `SEC-4` in `guard/reasons.py`:**
  - Present in `CONTRACTS.md`: `BAD_EVENT_SIGNATURE`, `INCOMPLETE_CHAIN`, `MAKER_IS_CHECKER`, `STEP_TIMEOUT`, `DUPLICATE_SIGN_REQUEST`
  - **New (need `thaer`'s approval):** `UNAUTHORIZED_EMITTER`, `DUAL_APPROVAL_MISSING`, `CHAIN_MISMATCH`

---

## 4. Role-Specific Notes for `SEC-2`

1. **Canonical JSON:** `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)` excluding `"sig"` when signing/verifying.
2. **State machine is a pure function:** `evaluate(events, request, policy, registry, now) -> Result(ok, reasons)` — collects **all** failing reasons (not just the first), in under **`5ms`** for a 7-event chain.
3. **Replay prevention:** `claim(payment_id, redis) -> bool` using `SET authorized:{payment_id} NX EX 86400`.
4. **Bad policy blocks startup:** `load_policy(path)` raises `PolicyError` on any error.
5. **Private keys:** Stored in `infra/secrets/keys/<svc>.pem` (gitignored); public keys only in `infra/keys/registry.json`.

---

## 5. Quick Agent Launch Template

```text
Role: SEC-2 (Approval-Chain Integrity: Ed25519, Payroll, Policies, State Machine, Idempotency)
Instructor: docs/plans/AI_AGENT_INSTRUCTOR.md
Role spec: docs/plans/roles/role-sec2-state-machine.md
Task: [TASK_ID] — read plan/tasks/phase[N]/[TASK_FILE].md and docs/plans/phases/phase-[N]-*.md
Branch: [BRANCH]
Follow Plan -> wait for "go" -> Implement -> Ruff & Verify -> Final Report.
```
