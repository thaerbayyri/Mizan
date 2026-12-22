"""Combined Markov + IsolationForest anomaly scorer (no pandas on hot path). Owner: AI-3 (P3-B).

See docs/CONTRACTS.md §4 and docs/plans/phases/phase-3-ai-integration.md.
HOLD-only: never blocks alone; emits up to 3 pure Arabic ``top_factors``.
"""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from bank.common.contracts import AnomalyResult, AuthorizeRequest, Event
from guard.anomaly.features import _compute_vector
from guard.anomaly.iforest import IForestModel
from guard.anomaly.markov import MarkovModel
from guard.anomaly.tokens import TokenContext, tokenize

DEFAULT_MODELS_DIR = Path(os.getenv("ANOMALY_MODELS_DIR", "guard/anomaly/models"))

_STATE: dict[str, Any] = {
    "loaded": False,
    "markov": None,
    "context": None,
    "iforest": None,
    "threshold": 0.995,
    "markov_threshold": 0.995,
    "iforest_threshold": 0.995,
    "weights": (0.6, 0.4),
}


def load_models(models_dir: str | Path | None = None) -> None:
    """Load trained Markov, TokenContext, IForest, and calibrated thresholds."""
    mdir = Path(models_dir) if models_dir is not None else DEFAULT_MODELS_DIR
    markov = MarkovModel.load(mdir / "markov.joblib")
    context = joblib.load(mdir / "token_context.joblib")
    iforest = IForestModel.load(mdir / "iforest.joblib")

    thr_path = mdir / "thresholds.json"
    thr_data = json.loads(thr_path.read_text(encoding="utf-8")) if thr_path.is_file() else {}
    _STATE.update(
        {
            "loaded": True,
            "markov": markov,
            "context": context,
            "iforest": iforest,
            "threshold": float(thr_data.get("combined_threshold", 0.995)),
            "markov_threshold": float(thr_data.get("markov_threshold", 0.995)),
            "iforest_threshold": float(thr_data.get("iforest_threshold", 0.95)),
            "weights": (
                float(thr_data.get("w_markov", 0.6)),
                float(thr_data.get("w_iforest", 0.4)),
            ),
        }
    )


def _history_to_feature_vector(req: AuthorizeRequest, history: list[Event]) -> np.ndarray:
    if not history:
        return _compute_vector([], datetime.now(UTC))
    recs = [
        {
            "service_id": ev.service_id,
            "amount_jod": ev.amount_jod,
            "beneficiary_id": ev.beneficiary_id,
            "op_type": ev.op_type,
            "channel": ev.channel,
            "actor_id": ev.actor_id,
        }
        for ev in history
    ]
    ts_raw = history[-1].ts
    ref_dt = datetime.fromisoformat(ts_raw) if isinstance(ts_raw, str) else ts_raw
    if ref_dt.tzinfo is None:
        ref_dt = ref_dt.replace(tzinfo=UTC)
    return _compute_vector(recs, ref_dt)


def score(
    req: AuthorizeRequest,
    history: list[Event],
    *,
    feature_vector: np.ndarray | None = None,
) -> AnomalyResult:
    """Compute combined anomaly score strictly without pandas (target < 10 ms)."""
    if not _STATE["loaded"]:
        load_models()

    markov: MarkovModel = _STATE["markov"]
    ctx: TokenContext = _STATE["context"]
    iforest: IForestModel = _STATE["iforest"]
    w_m, w_i = _STATE["weights"]

    m_score = 0.0
    m_factors: list[str] = []
    if history:
        tokens = tokenize(history, ctx)
        m_score, m_factors = markov.score(tokens, service_id=req.service_id)

    vec = feature_vector if feature_vector is not None else _history_to_feature_vector(req, history)
    i_score, i_factors = iforest.score(vec)

    blended = min(1.0, max(0.0, w_m * m_score + w_i * i_score))
    is_anomalous = blended >= _STATE["threshold"] or m_score >= _STATE["markov_threshold"]
    final_score = max(blended, m_score if m_score >= _STATE["markov_threshold"] else blended)

    factors: list[str] = []
    for f in m_factors + i_factors:
        if f not in factors:
            factors.append(f)
        if len(factors) >= 3:
            break

    return AnomalyResult(
        score=round(float(min(1.0, max(0.0, final_score))), 4),
        is_anomalous=bool(is_anomalous),
        top_factors=factors,
        model="combined",
    )


# Eagerly load on import so guard.anomaly.reload_backend("combined") marks
# MODEL_DEGRADED=True immediately if any model artifact is missing.
load_models()
