"""Calibrate combined anomaly thresholds on day_13 and write thresholds.json. Owner: AI-3 (P3-B)."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import joblib
import numpy as np
import pandas as pd

from guard.anomaly.features import FeatureContext, _compute_vector
from guard.anomaly.iforest import IForestModel
from guard.anomaly.manifest import verify_artifact
from guard.anomaly.markov import MarkovModel
from guard.anomaly.tokens import TokenContext, tokenize
from guard.anomaly.tz import PRE_SIGN_EVENT_TYPES


def _build_minute_vectors(
    df: pd.DataFrame, feat_ctx: FeatureContext
) -> dict[tuple[str, int], np.ndarray]:
    created = df[df["type"] == "CREATED"].copy()
    created["ts"] = pd.to_datetime(created["ts"], utc=True)
    created["minute_epoch"] = (created["ts"].astype("int64") // 10**9 // 60) * 60
    vectors: dict[tuple[str, int], np.ndarray] = {}
    for (svc, minute_epoch), grp in created.groupby(["service_id", "minute_epoch"], sort=False):
        recs = grp[
            ["service_id", "amount_jod", "beneficiary_id", "op_type", "channel", "actor_id"]
        ].to_dict(orient="records")
        ref_dt = datetime.fromtimestamp(int(minute_epoch), tz=UTC)
        vectors[(str(svc), int(minute_epoch))] = _compute_vector(recs, ref_dt, feat_ctx)
    return vectors


def calibrate(
    data_dir: Path = Path("data/sim"),
    models_dir: Path = Path("guard/anomaly/models"),
    calib_day: int = 13,
    target_hold_rate: float = 0.003,
) -> dict[str, object]:
    markov = MarkovModel.load(models_dir / "markov.joblib")
    ctx_path = models_dir / "token_context.joblib"
    verify_artifact(ctx_path)
    ctx: TokenContext = joblib.load(ctx_path)
    iforest = IForestModel.load(models_dir / "iforest.joblib")

    feat_ctx = FeatureContext(
        known_beneficiaries=set(ctx.known_beneficiaries),
        known_op_types_by_service={
            "payments_svc": {"outgoing_transfer"},
            "payroll_svc": {"salary_batch"},
        },
    )

    raw_df = pd.read_parquet(data_dir / f"day_{calib_day:02d}.parquet")
    pre_df = raw_df[raw_df["type"].isin(PRE_SIGN_EVENT_TYPES)].sort_values(["payment_id", "ts"])
    minute_vecs = _build_minute_vectors(raw_df, feat_ctx)

    m_scores: list[float] = []
    i_scores: list[float] = []
    blended: list[float] = []
    w_m, w_i = 0.6, 0.4

    for _pid, grp in pre_df.groupby("payment_id", sort=False):
        events = grp.to_dict(orient="records")
        if not events:
            continue
        svc = str(events[0]["service_id"])
        toks = tokenize([SimpleNamespace(**e) for e in events], ctx)  # type: ignore[arg-type]
        ms, _ = markov.score(toks, service_id=svc)
        ref_ts = pd.to_datetime(events[0]["ts"], utc=True)
        minute_epoch = int(ref_ts.timestamp() // 60) * 60
        vec = minute_vecs.get((svc, minute_epoch))
        if vec is None:
            vec = _compute_vector([events[0]], ref_ts.to_pydatetime(), feat_ctx)
        isc, _ = iforest.score(vec)
        m_scores.append(ms)
        i_scores.append(isc)
        blended.append(w_m * ms + w_i * isc)

    # Split target budget across the 3 OR gates so combined HOLD rate stays < 0.5%.
    q_m = (1.0 - (target_hold_rate * 0.6)) * 100.0
    q_i = (1.0 - (target_hold_rate * 0.2)) * 100.0
    q_c = (1.0 - (target_hold_rate * 0.2)) * 100.0
    m_thr = float(np.percentile(m_scores, q_m)) if m_scores else 0.998
    i_thr = float(np.percentile(i_scores, q_i)) if i_scores else 0.99
    c_thr = float(np.percentile(blended, q_c)) if blended else 0.995

    m_thr_final = round(min(max(m_thr, 0.995), 0.9985), 4)
    i_thr_final = round(min(max(i_thr, 0.95), 0.999), 4)
    c_thr_final = round(min(max(c_thr, 0.95), 0.995), 4)

    payload = {
        "version": 1,
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "calibration_day": calib_day,
        "target_hold_rate": target_hold_rate,
        "w_markov": w_m,
        "w_iforest": w_i,
        "markov_threshold": m_thr_final,
        "iforest_threshold": i_thr_final,
        "combined_threshold": c_thr_final,
        "calibration_chains": len(m_scores),
    }
    out_path = models_dir / "thresholds.json"
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Calibrate combined anomaly thresholds on day_13")
    parser.add_argument("--data", default="data/sim")
    parser.add_argument("--models", default="guard/anomaly/models")
    parser.add_argument("--calib-day", type=int, default=13)
    args = parser.parse_args()

    result = calibrate(Path(args.data), Path(args.models), calib_day=args.calib_day)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
