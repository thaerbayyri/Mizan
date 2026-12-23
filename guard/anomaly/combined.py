"""Combined Markov + IsolationForest anomaly scorer (no pandas on hot path). Owner: AI-3 (P3-B).

See docs/CONTRACTS.md §4 and docs/plans/phases/phase-3-ai-integration.md.
HOLD-only: never blocks alone; emits up to 3 English ``top_factors``.
"""

from __future__ import annotations

import json
import os
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from bank.common.contracts import AnomalyResult, AuthorizeRequest, Event
from guard.anomaly.features import FeatureContext, _compute_vector
from guard.anomaly.iforest import IForestModel
from guard.anomaly.manifest import verify_artifact
from guard.anomaly.markov import MarkovModel
from guard.anomaly.tokens import TokenContext, tokenize
from guard.anomaly.tz import PRE_SIGN_EVENT_TYPES

DEFAULT_MODELS_DIR = Path(os.getenv("ANOMALY_MODELS_DIR", "guard/anomaly/models"))

_STATE_LOCK = threading.RLock()
_STATE: dict[str, Any] = {
    "loaded": False,
    "markov": None,
    "context": None,
    "feature_context": None,
    "iforest": None,
    "threshold": 0.995,
    "markov_threshold": 0.995,
    "iforest_threshold": 0.95,
    "weights": (0.6, 0.4),
}


def load_models(models_dir: str | Path | None = None) -> None:
    """Load trained Markov, TokenContext, IForest, and calibrated thresholds."""
    mdir = (
        Path(models_dir)
        if models_dir is not None
        else Path(os.getenv("ANOMALY_MODELS_DIR", str(DEFAULT_MODELS_DIR)))
    )
    markov = MarkovModel.load(mdir / "markov.joblib")
    ctx_path = mdir / "token_context.joblib"
    verify_artifact(ctx_path)
    context: TokenContext = joblib.load(ctx_path)
    iforest = IForestModel.load(mdir / "iforest.joblib")

    feat_ctx = FeatureContext(
        known_beneficiaries=set(context.known_beneficiaries),
        known_op_types_by_service={
            "payments_svc": {"outgoing_transfer"},
            "payroll_svc": {"salary_batch"},
        },
    )

    thr_path = mdir / "thresholds.json"
    thr_data = json.loads(thr_path.read_text(encoding="utf-8")) if thr_path.is_file() else {}
    with _STATE_LOCK:
        _STATE.update(
            {
                "loaded": True,
                "markov": markov,
                "context": context,
                "feature_context": feat_ctx,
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


def get_feature_context() -> FeatureContext | None:
    with _STATE_LOCK:
        return _STATE.get("feature_context")


def _history_to_feature_vector(
    req: AuthorizeRequest, history: list[Event], feat_ctx: FeatureContext | None
) -> np.ndarray:
    created = [ev for ev in history if getattr(ev, "type", None) == "CREATED"]
    source = created if created else history
    if not source:
        return _compute_vector([], datetime.now(UTC), feat_ctx)
    recs = [
        {
            "service_id": ev.service_id,
            "amount_jod": ev.amount_jod,
            "beneficiary_id": ev.beneficiary_id,
            "op_type": ev.op_type,
            "channel": ev.channel,
            "actor_id": ev.actor_id,
        }
        for ev in source
    ]
    ts_raw = source[-1].ts
    ref_dt = datetime.fromisoformat(ts_raw) if isinstance(ts_raw, str) else ts_raw
    if ref_dt.tzinfo is None:
        ref_dt = ref_dt.replace(tzinfo=UTC)
    return _compute_vector(recs, ref_dt, feat_ctx)


def score(
    req: AuthorizeRequest,
    history: list[Event],
    *,
    feature_vector: np.ndarray | None = None,
) -> AnomalyResult:
    """Compute combined anomaly score strictly without pandas (target < 3 ms)."""
    with _STATE_LOCK:
        if not _STATE["loaded"]:
            load_models()
        markov: MarkovModel = _STATE["markov"]
        ctx: TokenContext = _STATE["context"]
        feat_ctx: FeatureContext | None = _STATE["feature_context"]
        iforest: IForestModel = _STATE["iforest"]
        w_m, w_i = _STATE["weights"]
        c_thr = float(_STATE["threshold"])
        m_thr = float(_STATE["markov_threshold"])
        i_thr = float(_STATE["iforest_threshold"])

    pre_sign = [ev for ev in history if getattr(ev, "type", None) in PRE_SIGN_EVENT_TYPES]
    m_score = 0.0
    m_factors: list[str] = []
    if pre_sign:
        tokens = tokenize(pre_sign, ctx)
        m_score, m_factors = markov.score(tokens, service_id=req.service_id)

    vec = (
        feature_vector
        if feature_vector is not None
        else _history_to_feature_vector(req, pre_sign, feat_ctx)
    )
    i_score, i_factors = iforest.score(vec)

    blended = min(1.0, max(0.0, w_m * m_score + w_i * i_score))
    is_anomalous = blended >= c_thr or m_score >= m_thr or i_score >= i_thr
    final_score = blended
    if m_score >= m_thr:
        final_score = max(final_score, m_score)
    if i_score >= i_thr:
        final_score = max(final_score, i_score)

    factors: list[str] = []
    for f in (i_factors + m_factors) if i_score >= i_thr else (m_factors + i_factors):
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
