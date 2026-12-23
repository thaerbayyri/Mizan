# Anomaly Detection Interface (`guard/anomaly`)

Provides the frozen interface between the Flow Guard security pipeline and the AI anomaly models (Markov + IsolationForest). See [`docs/CONTRACTS.md`](../../docs/CONTRACTS.md) §4.

## How the security team calls it

```python
from guard.anomaly import AnomalyResult, score
import guard.anomaly as anomaly

result: AnomalyResult = score(req, history)
if result.is_anomalous:
    reasons.append("UNUSUAL_SEQUENCE")
```

- **AI never blocks alone:** `is_anomalous=True` adds `UNUSUAL_SEQUENCE` (→ `HOLD`), never `BLOCK` or `FREEZE`.
- **Fail-safe wrapper:** If the active scorer raises any exception, `score()` catches it and returns:
  ```python
  AnomalyResult(
      score=1.0,
      is_anomalous=True,
      top_factors=["Model evaluation failed"],
      model="error",
  )
  ```
  so the guard HOLDs instead of ALLOWing.
- **Health flag:** Expose `guard.anomaly.MODEL_DEGRADED` on `/health`. It becomes `True` if `ANOMALY_BACKEND=combined` fails to load its model files and falls back to `stub`.

## Backend selection

Set `ANOMALY_BACKEND`:
- `stub` (default): always returns `score=0.0`, `is_anomalous=False`, `model="stub"`.
- `combined`: loads `guard/anomaly/combined.py` (added in Phase 3).

## Latency budget

- Stub backend: **< 1 ms**
- Markov model: **< 2 ms**
- Full `score()` call (Markov + IsolationForest combined): **< 10 ms**
