# Agent Role Card: `AI-2` (`Markov` Sequence Model & Clean Run)

> **Human orchestrator:** `thaer` · **Scope:** Catch unusual "how" even when every individual step looks valid (primary defense against employee collusion — Scenario 9), then verify a clean offline run from scratch.
> **Master guide:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md) · **Original source:** [`plan/jodi-tasks/TASKS.md`](../../../plan/jodi-tasks/TASKS.md)

---

## 1. Files Owned by This Role (Unified & Updated List)

**Existing files `[STUB]`:**
- `guard/anomaly/markov.py`

**New files required by `P*.md` tasks `[CREATE]`:**
- `tests/fixtures/sample_events.json`, `tests/fixtures/make_samples.py`, `tests/unit/test_fixtures.py` (`P0-G`)
- `guard/anomaly/tokens.py` (`P1-G`, `P3-A` — missing from old `ROLE_PROMPT.md`!)
- `guard/anomaly/train_markov.py` (`P2-G` — missing from old `ROLE_PROMPT.md`!)
- `tests/unit/test_markov.py`
- `results/markov_eval.md` (`P2-G`)
- `tests/scenarios/test_09_collusion.py` (Markov assertions in `P3-A`; `AI-3` completes the combined part in `P3-C` sequentially)
- `scripts/clean_run.sh`, `docs/OFFLINE.md` (`P4-G`)
- Unified model output: **`guard/anomaly/models/markov.joblib`** (not `models/`)

**Shared-file entries `[ENTRY]`:**
- `Makefile`: `prefetch` target (already stubbed — review and coordinate with `thaer` in `P4-G`).

**Forbidden `[FORBIDDEN]`:** `guard/anomaly/{__init__,stub,features,iforest,combined,train,evaluate,baselines,train_iforest}.py` (owned by `AI-3`), the rest of `guard/*`, `bank/*`, `infra/*`, `simulator/*`, `dashboard/*`, `docker-compose.yml`.

---

## 2. Task Sequence (In Order)

| Phase | Task | Title | Branch | Depends On | Prompt File |
| --- | --- | --- | --- | --- | --- |
| 0 | `P0-G` | Manual event sample (`sample_events.json`) | `ai2/fixtures` | `P0-B` | [`P0-G`](../../../plan/tasks/phase0/P0-G_AI-2_sample-fixtures.md) |
| 1 | `P1-G` | Event tokens & Markov v1 | `ai2/markov` | `P0-G` | [`P1-G`](../../../plan/tasks/phase1/P1-G_AI-2_markov-v1.md) |
| 2 | `P2-G` | Train Markov on real data | `ai2/markov-real` | `P1-F` | [`P2-G`](../../../plan/tasks/phase2/P2-G_AI-2_markov-real.md) |
| 3 | `P3-A` | Final Markov handoff (S09 Markov part) | `ai2/markov-final` | `P2-G` | [`P3-A`](../../../plan/tasks/phase3/P3-A_AI-2_markov-final.md) |
| 4 | `P4-G` | Clean-machine run from scratch | `ai2/clean-run` | `G3` | [`P4-G`](../../../plan/tasks/phase4/P4-G_AI-2_clean-run.md) |

---

## 3. Handoffs & Interfaces with Other Roles

- **Receives from:** `SEC-4` (`contracts.py`), `AI-1` (`data/sim/day_01..14.parquet` for `P2-G`).
- **Delivers to:**
  - `AI-3`: `tests/fixtures/sample_events.json` (for `P1-H`) and `markov.py` + `tokens.py` + `guard/anomaly/models/markov.joblib` (for `P3-B`).
  - `thaer`: `scripts/clean_run.sh` and `docs/OFFLINE.md` (Gate `G4`).

---

## 4. Role-Specific Notes for `AI-2`

1. **Event tokens (`tokens.py`):** Include event type and context + hour bucket (`work` 08–16 / `evening` 16–22 / `night`) + amount bucket (`S < 1,000` / `M <= 50,000` / `L > 50,000`) + `pair=known|new` + `ben=known|new`.
2. **Training:** Train on `day_01..12` only (never touch `day_14` during training), with Laplace smoothing `alpha=1`. Measure on `day_13` at thresholds `0.95`, `0.99`, `0.995`.
3. **`top_factors` quality:** Human-readable **Arabic** text only (two rarest transitions); never leak raw tokens like `pair=new`.
4. **Latency:** `score` per payment under **`2ms`**.
5. **Save path:** **`guard/anomaly/models/markov.joblib`**.
6. **Windows note (`P4-G`):** `scripts/clean_run.sh` requires `bash` (Git Bash or WSL) — include a PowerShell equivalent in `docs/OFFLINE.md`.

---

## 5. Quick Agent Launch Template

```text
Role: AI-2 (Markov Sequence Model & Clean-Machine Offline Run)
Instructor: docs/plans/AI_AGENT_INSTRUCTOR.md
Role spec: docs/plans/roles/role-ai2-markov.md
Task: [TASK_ID] — read plan/tasks/phase[N]/[TASK_FILE].md and docs/plans/phases/phase-[N]-*.md
Branch: [BRANCH]
Follow Plan -> wait for "go" -> Implement -> Ruff & Verify -> Final Report.
```
