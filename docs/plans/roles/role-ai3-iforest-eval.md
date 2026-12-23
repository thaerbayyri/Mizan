# Agent Role Card: `AI-3` (`IsolationForest`, `baselines.json`, Fusion, Thresholds & Evaluation)

> **Human orchestrator:** `thaer` · **Scope:** Catch volume and cadence anomalies (Scenario 6), unify the anomaly interface and combine `Markov + IsolationForest` with calibrated thresholds, generate `baselines.json` for the circuit breaker, and enforce honest cross-report numbers.
> **Master guide:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md) · **Original source:** [`plan/jodi-tasks/TASKS.md`](../../../plan/jodi-tasks/TASKS.md)

---

## 1. Files Owned by This Role (Unified & Updated List)

**Existing files `[STUB]`:**
- `guard/anomaly/__init__.py`, `guard/anomaly/stub.py`
- `guard/anomaly/features.py`, `guard/anomaly/iforest.py`, `guard/anomaly/train.py`

**New files required by `P*.md` tasks `[CREATE]`:**
- `guard/anomaly/README.md` (`P0-H`)
- `guard/anomaly/baselines.py`, `guard/anomaly/train_iforest.py` (`P2-H` — missing from old `ROLE_PROMPT.md`!)
- `guard/anomaly/combined.py`, `guard/anomaly/evaluate.py` (`P3-B`, `P3-C` — missing from old `ROLE_PROMPT.md`!)
- `tests/unit/test_anomaly_interface.py`, `tests/unit/test_features.py`, `tests/unit/test_iforest.py`, `tests/unit/test_baselines.py`, `tests/unit/test_numbers_consistency.py`
- `tests/scenarios/test_06_smurfing.py`, `tests/scenarios/test_10_ai_hold_only.py`, and the combined assertions in `tests/scenarios/test_09_collusion.py` (after `P3-A`)
- `results/ai_eval.md` (`P3-C`)
- Unified model outputs (in **`guard/anomaly/models/`**): `iforest.joblib`, `thresholds.json`, `baselines.json`

**Shared-file entries `[ENTRY]`:**
- `Makefile`: `train` target (propose to `thaer` / `SEC-4` in `P3-B`).

**Forbidden `[FORBIDDEN]`:** `guard/anomaly/{markov,tokens,train_markov}.py` (owned by `AI-2`), the rest of `guard/*`, `bank/*`, `infra/*`, `simulator/*`, `dashboard/*`.

---

## 2. Task Sequence (In Order)

| Phase | Task | Title | Branch | Depends On | Prompt File |
| --- | --- | --- | --- | --- | --- |
| 0 | `P0-H` | Anomaly interface & stub (`stub.py`) | `ai3/interface` | `P0-B` | [`P0-H`](../../../plan/tasks/phase0/P0-H_AI-3_anomaly-interface.md) |
| 1 | `P1-H` | Features & IsolationForest v1 | `ai3/iforest` | `P0-G`, `P0-H` | [`P1-H`](../../../plan/tasks/phase1/P1-H_AI-3_iforest-v1.md) |
| 2 | `P2-H` | Train IForest & generate `baselines.json` | `ai3/iforest-real` | `P1-F` | [`P2-H`](../../../plan/tasks/phase2/P2-H_AI-3_iforest-baselines.md) |
| 3 | `P3-B` | Fusion, threshold calibration, & guard wiring (`train`) | `ai3/combined` | `P3-A`, `P2-H` | [`P3-B`](../../../plan/tasks/phase3/P3-B_AI-3_combined-thresholds.md) |
| 3 | `P3-C` | Evaluation & tests for Scenarios 6, 9, & 10 | `ai3/eval` | `P3-B`, `P3-E` | [`P3-C`](../../../plan/tasks/phase3/P3-C_AI-3_eval-scenarios.md) |
| 4 | `P4-E` | Numbers consistency (`test_numbers_consistency.py`) | `ai3/numbers` | `P4-A` | [`P4-E`](../../../plan/tasks/phase4/P4-E_AI-3_numbers-consistency.md) |

---

## 3. Handoffs & Interfaces with Other Roles

- **Receives from:** `AI-1` (`data/sim/day_01..14.parquet`, `simulator/attacks/scenarios.py`), `AI-2` (`sample_events.json`, `markov.py` + `markov.joblib`), `SEC-4` (`results/metrics.md` for `P4-E`).
- **Delivers to:**
  - `SEC-4`: `guard/anomaly/stub.py` (Gate `G0`), then real `anomaly.score` (`combined`) + `MODEL_DEGRADED` + `results/ai_eval.md`.
  - `SEC-3`: `guard/anomaly/models/baselines.json` matching the JSON Schema in `docs/CONTRACTS.md` §3 (unblocks `P3-D`).

---

## 4. Role-Specific Notes for `AI-3`

1. **Strict data split:** `day_01..12` training, `day_13` threshold calibration (`HOLD <= 0.4%`), `day_14` held-out test only (never used for training or calibration).
2. **Same feature code (`features.py`)** runs in two paths: parquet files during training, and a live Redis window inside the guard. **No `pandas` in the hot path** — `anomaly.score` budget under **`10ms`**.
3. **Fusion (`combined.py`):** score = `max(markov_pct, iforest_pct)`, `is_anomalous = True` if either model exceeds its threshold; max 3 deduplicated Arabic `top_factors`. **On any exception:** guard returns `UNUSUAL_SEQUENCE` (→ `HOLD`) and never blocks (`BLOCK`).
4. **IsolationForest params:** `n_estimators=200`, `contamination="auto"`, `random_state=42`.
5. **Unified path:** **`guard/anomaly/models/`** (not `models/`).
6. **Hour keys in `baselines.json`:** `"0"` through `"23"` in `Asia/Amman`, validated against JSON Schema draft 2020-12.

---

## 5. Quick Agent Launch Template

```text
Role: AI-3 (IsolationForest, Baselines, Combined Model, Thresholds, Evaluation, Numbers Consistency)
Instructor: docs/plans/AI_AGENT_INSTRUCTOR.md
Role spec: docs/plans/roles/role-ai3-iforest-eval.md
Task: [TASK_ID] — read plan/tasks/phase[N]/[TASK_FILE].md and docs/plans/phases/phase-[N]-*.md
Branch: [BRANCH]
Follow Plan -> wait for "go" -> Implement -> Ruff & Verify -> Final Report.
```
