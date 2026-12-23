# Phase 3 · AI Integration (`Phase 3` · Gate `G3`)

> **Goal:** Combine `Markov` and `IsolationForest` into the real `anomaly.score` (keeping `stub` as a fallback), calibrate thresholds on `day_13` (`HOLD <= 0.4%`), enable dynamic circuit breaker limits from `baselines.json`, and verify Scenarios **6, 7, 9, and 10** with `/authorize` `p95 < 50ms`.
> **Reference:** [`docs/BUILD_SEQUENCE.md`](../../BUILD_SEQUENCE.md) · **Log:** [`docs/GATES.md`](../../GATES.md) · **Guide:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md)
> **Current status:** `PENDING` (starts after `G2` closes)

---

## 1. Prerequisites Before Launch

- [ ] **Gate `G2` = `PASS`** in [`docs/GATES.md`](../../GATES.md).
- [ ] `P2-G` (real Markov) and `P2-H` (IForest + `guard/anomaly/models/baselines.json`) merged to `main`.

---

## 2. Agent Spawn Waves

```mermaid
flowchart LR
    G2["Gate G2 PASS"] --> W1
    subgraph W1["Wave 1 — 3 parallel agents"]
        A["P3-A · AI-2 (markov final)"]
        D["P3-D · SEC-3 (breaker dynamic + S07)"]
        E["P3-E · AI-1 (scenario 6 & 9 data)"]
    end
    A --> B["Wave 2: P3-B · AI-3 (combined + thresholds + train)"]
    B --> C["Wave 3: P3-C · AI-3 (evaluate + S06/S09/S10)"]
    E --> C
    B --> F["Wave 3: P3-F · SEC-4 (integration review + G3)"]
    D --> F
    C --> Gate["Gate G3 (docs/GATES.md)"]
    F --> Gate
```

### Task Table

| Wave | Task | Title | Role | Branch | Depends On | Prompt File |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `P3-A` | Final Markov handoff (S09 Markov part) | [`AI-2`](../roles/role-ai2-markov.md) | `ai2/markov-final` | `P2-G` | [`P3-A`](../../../plan/tasks/phase3/P3-A_AI-2_markov-final.md) |
| 1 | `P3-D` | Dynamic circuit breaker limits (S07) | [`SEC-3`](../roles/role-sec3-containment.md) | `sec3/dynamic-breaker` | `P2-H` (`baselines.json`) | [`P3-D`](../../../plan/tasks/phase3/P3-D_SEC-3_breaker-dynamic.md) |
| 1 | `P3-E` | Attack data generators for Scenarios 6 & 9 | [`AI-1`](../roles/role-ai1-data-dashboard.md) | `ai1/scenario-data` | `P1-F` | [`P3-E`](../../../plan/tasks/phase3/P3-E_AI-1_scenario-data.md) |
| 2 | `P3-B` | Fusion, threshold calibration, & guard wiring (`train`) | [`AI-3`](../roles/role-ai3-iforest-eval.md) | `ai3/combined` | `P3-A`, `P2-H` | [`P3-B`](../../../plan/tasks/phase3/P3-B_AI-3_combined-thresholds.md) |
| 3 | `P3-C` | Evaluation & tests for Scenarios 6, 9, & 10 | [`AI-3`](../roles/role-ai3-iforest-eval.md) | `ai3/eval` | `P3-B`, `P3-E` | [`P3-C`](../../../plan/tasks/phase3/P3-C_AI-3_eval-scenarios.md) |
| 3 | `P3-F` | Integration review, final wiring, & `G3` closure | [`SEC-4`](../roles/role-sec4-lead-integration.md) | `sec4/integration` | `P3-B`, `P3-D` | [`P3-F`](../../../plan/tasks/phase3/P3-F_SEC-4_integration-review.md) |

---

## 3. Performance Budgets & Governing Constraints

| Constraint | Upper Limit / Requirement |
| --- | --- |
| `markov.score` | `< 2ms` per payment |
| Total `anomaly.score` (`combined`) | `< 10ms` (no `pandas` in the hot path) |
| `/authorize` `p95` | `< 50ms` under `normal_day.py --rate 10 --duration 300` |
| Model `HOLD` rate on `day_13` | `<= 0.4%` (to keep total under `0.5%` on `day_14`) |
| AI authority | Adds `UNUSUAL_SEQUENCE` (→ `HOLD`) only; **never blocks (`BLOCK`/`FREEZE`) alone** |
| `top_factors` text | Human-readable Arabic (max 3), no internal codes like `pair=new` |
| Model path | `guard/anomaly/models/{markov.joblib,iforest.joblib,thresholds.json,baselines.json}` |

---

## 4. Shared-File Coordination in Phase 3

- **`Makefile` target `train`:** Proposed by `AI-3` in `P3-B`, applied by `thaer` / `SEC-4` (in `P3-F` if needed).
- **`docker-compose.yml` (`guard`):** Set `ANOMALY_BACKEND=combined` as default and mount `guard/anomaly/models/` read-only (`:ro`).
- **`tests/scenarios/test_09_collusion.py`:** Shared in two stages — `P3-A` (`AI-2`) writes the Markov-level check, and `P3-C` (`AI-3`) adds the full combined check sequentially (no concurrency).

---

## 5. Verification Commands & Gate `G3` Closure

```powershell
# PowerShell
python -m guard.anomaly.train
$env:ANOMALY_BACKEND = "combined"
docker compose up -d --build guard
python simulator/normal_day.py --rate 10 --duration 300
python -m ruff check . && python -m ruff format --check .
python -P -m pytest -m "not integration"
python -P -m pytest -m scenario -k "06 or 07 or 09 or 10"
python -P -m pytest -m integration
```

**`G3` exit criteria:**
- [ ] `GET /health` on the guard shows the model loaded and healthy (`MODEL_DEGRADED = false`).
- [ ] `results/ai_eval.md` is script-generated and shows real numbers on `day_14`, Scenario `6`, and Scenario `9`.
- [ ] All **12** scenarios pass (`01`…`12`).
- [ ] `P3-F` updated [`docs/GATES.md`](../../GATES.md) to `PASS` with commands and results.
