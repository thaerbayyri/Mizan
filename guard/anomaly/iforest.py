"""IsolationForest volume/rhythm anomaly model (no hot-path pandas). Owner: AI-3.

See docs/TEAM_TASKS.md (AI-3) and P1-H.
Uses pre-extracted compact tree arrays for sub-millisecond single-row scoring
that matches scikit-learn's IsolationForest path-length calculation.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import TYPE_CHECKING, Any

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest

from guard.anomaly.features import FEATURES
from guard.anomaly.manifest import update_manifest, verify_artifact

if TYPE_CHECKING:
    import pandas as pd

_EULER_GAMMA = 0.5772156649015329

_FEATURE_DESCRIPTIONS: dict[str, str] = {
    "count": "Transaction count significantly above normal",
    "sum_jod": "Total amount significantly above normal",
    "mean_jod": "Average payment amount significantly above normal",
    "distinct_beneficiaries": "Distinct beneficiaries significantly above normal",
    "new_beneficiaries": "New beneficiaries significantly above normal",
    "new_op_types": "New operation types observed on this service",
    "distinct_channels": "Simultaneous activity across more channels than usual",
    "distinct_actors": "Distinct staff actors significantly above normal",
    "hour_sin": "Unusual activity time of day",
    "hour_cos": "Unusual activity time of day",
    "is_business_day": "Activity outside normal business days",
}


def _avg_path_length(n: int) -> float:
    if n <= 1:
        return 0.0
    if n == 2:
        return 1.0
    return 2.0 * (math.log(n - 1.0) + _EULER_GAMMA) - (2.0 * (n - 1.0)) / n


def _extract_fast_trees(
    model: IsolationForest,
) -> tuple[list[tuple[list[int], list[int], list[int], list[float], list[float]]], float, float]:
    """Extract compact per-tree traversal tables for sub-millisecond inference."""
    trees: list[tuple[list[int], list[int], list[int], list[float], list[float]]] = []
    for est in model.estimators_:
        t = est.tree_
        left = t.children_left.tolist()
        right = t.children_right.tolist()
        feat = t.feature.tolist()
        thr = t.threshold.tolist()
        leaf_c = [_avg_path_length(int(n)) for n in t.n_node_samples.tolist()]
        trees.append((left, right, feat, thr, leaf_c))
    c_max = _avg_path_length(int(model._max_samples))
    offset = float(model.offset_)
    return trees, c_max, offset


class IForestModel:
    """Wrapper around scikit-learn IsolationForest producing [0, 1] scores in < 1 ms."""

    def __init__(self, *, n_estimators: int = 100, random_state: int = 42) -> None:
        self.model = IsolationForest(
            n_estimators=n_estimators,
            contamination="auto",
            random_state=random_state,
        )
        self.feature_names: list[str] = list(FEATURES)
        self.train_p99: np.ndarray = np.zeros(len(FEATURES), dtype=np.float64)
        self.min_raw: float = -0.5
        self.max_raw: float = 0.5
        self._fast_trees: list[Any] | None = None
        self._c_max: float = 1.0
        self._offset: float = -0.5

    def _ensure_fast_trees(self) -> None:
        if self._fast_trees is None:
            self._fast_trees, self._c_max, self._offset = _extract_fast_trees(self.model)

    def _raw_score_fast(self, row: list[float]) -> float:
        self._ensure_fast_trees()
        assert self._fast_trees is not None
        total_depth = 0.0
        for left, right, feat, thr, leaf_c in self._fast_trees:
            node = 0
            depth = 0
            while left[node] != -1:
                if row[feat[node]] <= thr[node]:
                    node = left[node]
                else:
                    node = right[node]
                depth += 1
            total_depth += depth + leaf_c[node]
        mean_depth = total_depth / len(self._fast_trees)
        anomaly_s = 2.0 ** (-mean_depth / self._c_max) if self._c_max > 0 else 0.5
        # sklearn decision_function = -anomaly_s - offset_ -> negate so higher = more anomalous
        return anomaly_s + self._offset

    def fit(self, df: pd.DataFrame) -> IForestModel:
        x = df[self.feature_names].to_numpy(dtype=np.float64)
        self.model.fit(x)
        self._fast_trees, self._c_max, self._offset = _extract_fast_trees(self.model)
        # decision_function: lower = more anomalous -> negate so higher = more anomalous
        raw = -self.model.decision_function(x)
        self.min_raw = float(np.percentile(raw, 1))
        # Normalize with 5% headroom above training max so normal busy minutes stay < 0.96
        # while extreme bursts (e.g. 15-tx smurfing) saturate at 1.0.
        self.max_raw = float(np.max(raw)) * 1.05
        if abs(self.max_raw - self.min_raw) < 1e-9:
            self.max_raw = self.min_raw + 1.0
        self.train_p99 = np.percentile(x, 99, axis=0)
        return self

    def score(self, vector: np.ndarray) -> tuple[float, list[str]]:
        arr = np.asarray(vector, dtype=np.float64).reshape(-1)
        raw = self._raw_score_fast(arr.tolist())
        normalized = (raw - self.min_raw) / (self.max_raw - self.min_raw)
        score_val = float(min(1.0, max(0.0, normalized)))

        # Identify up to 2 features most above their training p99.
        ratios: list[tuple[float, str]] = []
        for idx, name in enumerate(self.feature_names):
            if name in {"hour_sin", "hour_cos", "is_business_day"}:
                continue
            p99 = float(self.train_p99[idx])
            if arr[idx] > p99:
                excess = (arr[idx] - p99) / (p99 + 1.0)
                ratios.append((float(excess), name))
        ratios.sort(key=lambda item: item[0], reverse=True)
        factors: list[str] = []
        for _ex, name in ratios[:2]:
            phrase = _FEATURE_DESCRIPTIONS.get(name, "Unusual volume activity")
            if phrase not in factors:
                factors.append(phrase)
        return score_val, factors

    def save(self, path: str | Path) -> None:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, out)
        update_manifest(out.parent, out)

    @classmethod
    def load(cls, path: str | Path) -> IForestModel:
        p = Path(path)
        verify_artifact(p)
        model = joblib.load(p)
        if not isinstance(model, cls):
            raise TypeError(f"Expected IForestModel at {path}")
        model._ensure_fast_trees()
        return model
