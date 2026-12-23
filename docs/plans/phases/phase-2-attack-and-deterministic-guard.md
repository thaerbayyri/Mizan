# Phase 2 · Attack & Deterministic Guard (`Phase 2` · Gate `G2`)

> **Goal:** Prove the Binance-style attack succeeds without the guard (`results/baseline.json`), then build all deterministic guard controls (`mTLS + attestor + provenance + state_machine + idempotency + guard token + guarded signer + sensitive_ops + review_queue`) so the first malicious request is blocked immediately.
> **Numbering note:** Phase 2 skips `P2-I` (sequence is `P2-A`…`P2-H` then `P2-J`; total **9 tasks**).
> **Reference:** [`docs/BUILD_SEQUENCE.md`](../../BUILD_SEQUENCE.md) · **Log:** [`docs/GATES.md`](../../GATES.md) · **Guide:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md)
> **Current status:** `PENDING` (starts after `G1` closes)

---

## 1. Prerequisites Before Launch

- [ ] **Gate `G1` = `PASS`** in [`docs/GATES.md`](../../GATES.md).
- [ ] `data/sim/day_01..14.parquet` ready for training `P2-G` and `P2-H`.
- [ ] **Final decision from `thaer` on the 4 extra reason codes** before launching `P2-E`:
  `UNAUTHORIZED_EMITTER`, `DUAL_APPROVAL_MISSING`, `CHAIN_MISMATCH`, `OP_NOT_ALLOWED`.

---

## 2. Agent Spawn Waves

```mermaid
flowchart LR
    G1["Gate G1 PASS"] --> W1
    subgraph W1["Wave 1 — 6 independent tasks"]
        A["P2-A · SEC-4 (rogue + baseline)"]
        B["P2-B · SEC-2 (policies + state machine + idempotency)"]
        C["P2-C · SEC-1 (mTLS + attestor + provenance)"]
        G["P2-G · AI-2 (markov real)"]
        H["P2-H · AI-3 (iforest + baselines.json)"]
        J["P2-J · AI-1 (dashboard v1)"]
    end
    B --> E["Wave 2: P2-E · SEC-4 (guard API + decision + reasons + token)"]
    C --> E
    E --> D["Wave 3: P2-D · SEC-1 (signer guarded + S11)"]
    E --> F["Wave 3: P2-F · SEC-3 (sensitive ops + review + S08)"]
    D --> Gate["Gate G2 (docs/GATES.md)"]
    F --> Gate
    G --> Gate
    H --> Gate
    J --> Gate
```

### Task Table

| Wave | Task | Title | Role | Branch | Depends On | Prompt File |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `P2-A` | Rogue container & attack baseline | [`SEC-4`](../roles/role-sec4-lead-integration.md) | `sec4/attack` | `G1` | [`P2-A`](../../../plan/tasks/phase2/P2-A_SEC-4_rogue-baseline.md) |
| 1 | `P2-B` | Policies, state machine, & replay prevention (S02–S05) | [`SEC-2`](../roles/role-sec2-state-machine.md) | `sec2/state-machine` | `P0-D` | [`P2-B`](../../../plan/tasks/phase2/P2-B_SEC-2_state-machine.md) |
| 1 | `P2-C` | mTLS, provenance, & image pinning (S01) | [`SEC-1`](../roles/role-sec1-provenance.md) | `sec1/provenance` | `P0-C` | [`P2-C`](../../../plan/tasks/phase2/P2-C_SEC-1_mtls-provenance.md) |
| 1 | `P2-G` | Train Markov on real simulated data | [`AI-2`](../roles/role-ai2-markov.md) | `ai2/markov-real` | `P1-F` | [`P2-G`](../../../plan/tasks/phase2/P2-G_AI-2_markov-real.md) |
| 1 | `P2-H` | Train IForest & `guard/anomaly/models/baselines.json` | [`AI-3`](../roles/role-ai3-iforest-eval.md) | `ai3/iforest-real` | `P1-F` | [`P2-H`](../../../plan/tasks/phase2/P2-H_AI-3_iforest-baselines.md) |
| 1 | `P2-J` | Monitoring dashboard skeleton (`dashboard v1`) | [`AI-1`](../roles/role-ai1-data-dashboard.md) | `ai1/dashboard` | `P1-A`, `P1-C` (`P2-E` for `/decisions`) | [`P2-J`](../../../plan/tasks/phase2/P2-J_AI-1_dashboard-v1.md) |
| 2 | `P2-E` | Guard API, decision engine, `reasons.py`, & `token.py` | [`SEC-4`](../roles/role-sec4-lead-integration.md) | `sec4/guard-api` | `P2-B`, `P2-C`, `P1-D`, `P1-E`, `P0-H` | [`P2-E`](../../../plan/tasks/phase2/P2-E_SEC-4_guard-api-decision.md) |
| 3 | `P2-D` | Signing gateway in `guarded` mode + fail-closed (S11) | [`SEC-1`](../roles/role-sec1-provenance.md) | `sec1/signer-guarded` | `P2-C`, `P0-D`, `P2-E` | [`P2-D`](../../../plan/tasks/phase2/P2-D_SEC-1_signer-guarded.md) |
| 3 | `P2-F` | Sensitive ops, review queue, & breaker wiring (S08) | [`SEC-3`](../roles/role-sec3-containment.md) | `sec3/sensitive-review` | `P2-E` | [`P2-F`](../../../plan/tasks/phase2/P2-F_SEC-3_sensitive-review.md) |

---

## 3. Shared-File Coordination in Phase 2

- **`docker-compose.yml`:** Edit sequentially (no concurrency):
  1. `P2-A` (`attack` profile for `rogue`).
  2. `P2-C` (`guard_nginx`, `signer_nginx`, `docker-proxy`).
  3. `P2-J` (`dashboard`: **change port from `8501:8000` to `8501:8501`** and healthcheck to `http://localhost:8501/_stcore/health`).
  4. `P2-E` (`guard` on `guard_internal` **only** — never attach it to `bank_net`).
- **`guard/api.py` (owned by `SEC-4`):** After `P2-F`, `thaer` / `SEC-4` adds the `include_router` line to mount `guard/api_review.py` from `SEC-3`.
- **`guard/reasons.py` (owned by `SEC-4`):** Contains all 14 codes from `CONTRACTS.md` + the 4 extra codes approved by `thaer`, in Arabic and English.
- **Model path:** `P2-G` and `P2-H` write to **`guard/anomaly/models/`** (not `models/`).

---

## 4. Critical Security & Technical Notes

- **IP note in `attestor.py` (`P2-C`):** nginx sees the client IP on `bank_net`; map the `bank_net` IP to the container `ImageID`. If `docker-socket-proxy` fails, return `None` → `UNTRUSTED_SOURCE` (fail-closed).
- **`P2-C` nginx check:** Keep `127.0.0.1` in healthchecks for Alpine nginx containers.
- **`P2-J` note:** Build the dashboard skeleton early in Wave 1, then wire `/decisions` once `P2-E` merges.

---

## 5. Verification Commands & Gate `G2` Closure

```powershell
# PowerShell
python scripts/pin_images.py
python -m ruff check . && python -m ruff format --check .
python -P -m pytest -m "not integration"
python -P -m pytest -m scenario -k "02 or 03 or 04 or 05 or 08"
# With Docker running in guarded mode:
$env:SIGNER_MODE = "guarded"
docker compose --profile attack up -d --build
python -P -m pytest -m integration tests/integration/test_guard_flow.py tests/integration/test_signer_guarded.py tests/scenarios/test_01_rogue_container.py tests/scenarios/test_11_fail_closed.py
```

**`G2` exit criteria:**
- [ ] `results/baseline.json` demonstrates a large loss in `legacy` mode.
- [ ] Scenarios **1, 2, 3, 4, 5, 8, 11, 12** pass.
- [ ] The first request from the rogue container in `guarded` mode is blocked with `UNTRUSTED_SOURCE`.
- [ ] `guard` is attached to `guard_internal` only, and `dashboard` is `healthy` on `8501`.
- [ ] `guard/anomaly/models/baselines.json` is ready for handoff to `P3-D`.
- [ ] Update [`docs/GATES.md`](../../GATES.md).
