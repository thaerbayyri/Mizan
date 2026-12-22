"""IsolationForest volume/rhythm anomaly model. Owner: AI-3.

See docs/TEAM_TASKS.md (AI-3) and P1-H.
"""

from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from guard.anomaly.features import FEATURES

_FEATURE_ARABIC: dict[str, str] = {
    "count": "عدد العمليات أعلى بكثير من المعتاد",
    "sum_jod": "مجموع المبالغ أعلى بكثير من المعتاد",
    "mean_jod": "متوسط قيمة الدفعة أعلى بكثير من المعتاد",
    "distinct_beneficiaries": "عدد مستفيدين مختلفين أعلى بكثير من المعتاد",
    "new_beneficiaries": "عدد مستفيدين جدد أعلى بكثير من المعتاد",
    "new_op_types": "ظهور أنواع عمليات جديدة على هذه الخدمة",
    "distinct_channels": "نشاط متزامن عبر عدة قنوات أكثر من المعتاد",
    "distinct_actors": "عدد موظفين مختلفين أعلى بكثير من المعتاد",
    "hour_sin": "توقيت النشاط غير معتاد",
    "hour_cos": "توقيت النشاط غير معتاد",
    "is_business_day": "نشاط خارج أيام العمل المعتادة",
}


class IForestModel:
    """Wrapper around scikit-learn IsolationForest producing [0, 1] scores."""

    def __init__(self, *, n_estimators: int = 200, random_state: int = 42) -> None:
        self.model = IsolationForest(
            n_estimators=n_estimators,
            contamination="auto",
            random_state=random_state,
        )
        self.feature_names: list[str] = list(FEATURES)
        self.train_p99: np.ndarray = np.zeros(len(FEATURES), dtype=np.float64)
        self.min_raw: float = -0.5
        self.max_raw: float = 0.5

    def fit(self, df: pd.DataFrame) -> IForestModel:
        x = df[self.feature_names].to_numpy(dtype=np.float64)
        self.model.fit(x)
        # decision_function: lower = more anomalous -> negate so higher = more anomalous
        raw = -self.model.decision_function(x)
        self.min_raw = float(np.min(raw))
        self.max_raw = float(np.max(raw))
        if abs(self.max_raw - self.min_raw) < 1e-9:
            self.max_raw = self.min_raw + 1.0
        self.train_p99 = np.percentile(x, 99, axis=0)
        return self

    def score(self, vector: np.ndarray) -> tuple[float, list[str]]:
        arr = np.asarray(vector, dtype=np.float64).reshape(1, -1)
        raw = float(-self.model.decision_function(arr)[0])
        normalized = (raw - self.min_raw) / (self.max_raw - self.min_raw)
        score_val = float(min(1.0, max(0.0, normalized)))

        # Identify up to 2 features most above their training p99.
        ratios: list[tuple[float, str]] = []
        row = arr[0]
        for idx, name in enumerate(self.feature_names):
            if name in {"hour_sin", "hour_cos", "is_business_day"}:
                continue
            p99 = float(self.train_p99[idx])
            if row[idx] > p99:
                excess = (row[idx] - p99) / (p99 + 1.0)
                ratios.append((float(excess), name))
        ratios.sort(key=lambda item: item[0], reverse=True)
        factors: list[str] = []
        for _ex, name in ratios[:2]:
            phrase = _FEATURE_ARABIC.get(name, "نشاط حجمي غير معتاد")
            if phrase not in factors:
                factors.append(phrase)
        return score_val, factors

    def save(self, path: str | Path) -> None:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, out)

    @classmethod
    def load(cls, path: str | Path) -> IForestModel:
        model = joblib.load(Path(path))
        if not isinstance(model, cls):
            raise TypeError(f"Expected IForestModel at {path}")
        return model
