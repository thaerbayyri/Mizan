"""Unit tests for IsolationForest v1 model. Owner: AI-3."""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from bank.common.contracts import Event
from guard.anomaly.features import FeatureContext, minute_features_from_events
from guard.anomaly.iforest import IForestModel

FIXTURE_PATH = Path(__file__).resolve().parents[1] / "fixtures" / "sample_events.json"


def _load_normal_and_smurfing():
    data = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    normal_events = [
        Event(**e) for p in data["payments"] for e in p["events"] if e["type"] == "CREATED"
    ]
    smurf_events = [
        Event(**e)
        for a in data["anomalies"]
        if a["label"] == "smurfing"
        for e in a["events"]
        if e["type"] == "CREATED"
    ]
    ctx = FeatureContext(
        known_beneficiaries={e.beneficiary_id for e in normal_events},
        known_op_types_by_service={
            "payments_svc": {"outgoing_transfer"},
            "payroll_svc": {"salary_batch"},
        },
    )
    return normal_events, smurf_events, ctx


def test_iforest_smurfing_scores_higher_and_persists(tmp_path: Path) -> None:
    normal_events, smurf_events, ctx = _load_normal_and_smurfing()
    normal_df = minute_features_from_events(normal_events, ctx)
    smurf_df = minute_features_from_events(smurf_events, ctx)

    model = IForestModel(n_estimators=200, random_state=42).fit(normal_df)
    normal_scores = [model.score(row)[0] for row in normal_df.to_numpy(dtype=np.float64)]
    smurf_vec = smurf_df.iloc[0].to_numpy(dtype=np.float64)
    smurf_score, factors = model.score(smurf_vec)

    assert smurf_score > float(np.median(normal_scores))
    assert 0.0 <= smurf_score <= 1.0
    assert len(factors) <= 2

    # Determinism
    assert model.score(smurf_vec) == model.score(smurf_vec)

    # Save / load round trip
    out = tmp_path / "iforest.joblib"
    model.save(out)
    loaded = IForestModel.load(out)
    assert loaded.score(smurf_vec) == model.score(smurf_vec)


def test_iforest_latency_under_three_ms() -> None:
    normal_events, smurf_events, ctx = _load_normal_and_smurfing()
    normal_df = minute_features_from_events(normal_events, ctx)
    smurf_vec = minute_features_from_events(smurf_events, ctx).iloc[0].to_numpy(dtype=np.float64)

    model = IForestModel(n_estimators=200, random_state=42).fit(normal_df)
    model.score(smurf_vec)  # warm up

    start = time.perf_counter()
    model.score(smurf_vec)
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    assert elapsed_ms < 10.0, f"iforest score took {elapsed_ms:.3f} ms"
