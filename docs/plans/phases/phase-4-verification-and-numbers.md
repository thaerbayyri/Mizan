# Phase 4 · Full Verification & Numbers (`Phase 4` · Gate `G4`)

> **Goal:** Produce real, reproducible numbers (`results/metrics.md`), attempt to break the guard (`docs/RED_TEAM.md`), benchmark with Locust, finalize the dashboard, verify cross-report number consistency, complete documentation, and confirm a clean offline run from scratch.
> **Reference:** [`docs/BUILD_SEQUENCE.md`](../../BUILD_SEQUENCE.md) · **Log:** [`docs/GATES.md`](../../GATES.md) · **Guide:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md)
> **Current status:** `PENDING` (starts after `G3` closes)

---

## 1. Prerequisites Before Launch

- [ ] **Gate `G3` = `PASS`** in [`docs/GATES.md`](../../GATES.md).
- [ ] All 12 scenarios pass, and `results/baseline.json` from `P2-A` is saved.

---

## 2. Agent Spawn Waves

```mermaid
flowchart LR
    G3["Gate G3 PASS"] --> W1
    subgraph W1["Wave 1 — Parallel (except P4-A before P4-E)"]
        A["P4-A · SEC-4 (guarded attack + metrics.md)"]
        B["P4-B · SEC-4 (red team + RED_TEAM.md)"]
        C["P4-C · SEC-3 (Locust bench)"]
        D["P4-D · AI-1 (dashboard final)"]
        F["P4-F · SEC-1 + SEC-2 (docs)"]
        G["P4-G · AI-2 (clean-machine offline run)"]
    end
    A --> E["Wave 2: P4-E · AI-3 (numbers consistency)"]
    W1 --> Gate["Gate G4 (docs/GATES.md)"]
    E --> Gate
```

### Task Table

| Wave | Task | Title | Role | Branch | Depends On | Prompt File |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `P4-A` | Guarded attack & `results/metrics.md` report | [`SEC-4`](../roles/role-sec4-lead-integration.md) | `sec4/report` | `G3` | [`P4-A`](../../../plan/tasks/phase4/P4-A_SEC-4_guarded-report.md) |
| 1 | `P4-B` | Red-team attempts to break the guard (`tests/redteam/`, `docs/RED_TEAM.md`) | [`SEC-4`](../roles/role-sec4-lead-integration.md) | `sec4/red-team` | `G3` | [`P4-B`](../../../plan/tasks/phase4/P4-B_SEC-4_red-team.md) |
| 1 | `P4-C` | Locust performance benchmark (`bench.py`) | [`SEC-3`](../roles/role-sec3-containment.md) | `sec3/bench` | `G3` | [`P4-C`](../../../plan/tasks/phase4/P4-C_SEC-3_bench.md) |
| 1 | `P4-D` | Finalize monitoring dashboard (RTL + freeze/reset + audit) | [`AI-1`](../roles/role-ai1-data-dashboard.md) | `ai1/dashboard-final` | `P2-J`, `P2-F`, `P3-D` | [`P4-D`](../../../plan/tasks/phase4/P4-D_AI-1_dashboard-final.md) |
| 1 | `P4-F` | Documentation (`ARCHITECTURE.md`, `DECISIONS.md`, `README.md` sections) | [`SEC-1`](../roles/role-sec1-provenance.md) + [`SEC-2`](../roles/role-sec2-state-machine.md) | `sec1/docs` then `sec2/docs` | `G3` | [`P4-F`](../../../plan/tasks/phase4/P4-F_SEC-1_docs.md) |
| 1 | `P4-G` | Clean-machine offline run (`clean_run.sh`, `OFFLINE.md`) | [`AI-2`](../roles/role-ai2-markov.md) | `ai2/clean-run` | `G3` | [`P4-G`](../../../plan/tasks/phase4/P4-G_AI-2_clean-run.md) |
| 2 | `P4-E` | Cross-report numbers consistency test | [`AI-3`](../roles/role-ai3-iforest-eval.md) | `ai3/numbers` | `P4-A` | [`P4-E`](../../../plan/tasks/phase4/P4-E_AI-3_numbers-consistency.md) |

---

## 3. Honesty & Quality Rules in Phase 4

- **No hand-typed numbers:** Every number in `results/metrics.md`, `results/ai_eval.md`, and slides must come from a reproducible script.
- **Full transparency:** If any of the 4 targets (`< 1%`, `< 5s`, `< 0.5%`, `< 50ms`) is missed, record the real number honestly with the reason and note that data is simulated.
- **Splitting `P4-F` in solo mode:** Run `SEC-1` first (`docs/ARCHITECTURE.md` + provenance/mTLS decisions in `DECISIONS.md`), then `SEC-2` (signing, state machine, and policy decisions + "How to change policy" section in `README.md`).
- **Windows note for `P4-G`:** `scripts/clean_run.sh` runs via Git Bash / WSL; document a PowerShell alternative inside `docs/OFFLINE.md`.
- **`Makefile` targets:** `bench` (`SEC-3`), `prefetch` (`AI-2`, already stubbed), and `report`/`guarded` (`SEC-4`) — merge via `thaer` without concurrent edits.

---

## 4. Verification Commands & Gate `G4` Closure

```powershell
# PowerShell
python scripts/run_guarded.py
python scripts/report.py
python scripts/bench.py
python -P -m pytest tests/redteam/
python -P -m pytest tests/unit/test_numbers_consistency.py
python scripts/verify_audit.py
python -m ruff check . && python -m ruff format --check .
bash scripts/clean_run.sh
```

**`G4` exit criteria:**
- [ ] `results/metrics.md` contains the 12-scenario table and all 4 metrics with real numbers.
- [ ] Every attempt in `docs/RED_TEAM.md` is documented with its outcome (succeeded/failed + fix if needed).
- [ ] `test_numbers_consistency.py` passes.
- [ ] `ARCHITECTURE.md`, `DECISIONS.md`, `OFFLINE.md`, and `README.md` sections are complete.
- [ ] Clean offline run succeeds and is recorded in [`docs/GATES.md`](../../GATES.md).
