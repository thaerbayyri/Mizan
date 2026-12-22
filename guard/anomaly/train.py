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

from guard.anomaly.features import _compute_vector
from guard.anomaly.iforest import IForestModel
from guard.anomaly.markov import MarkovModel
from guard.anomaly.tokens import TokenContext, tokenize


def calibrate(
    data_dir: Path = Path("data/sim"),
    models_dir: Path = Path("guard/anomaly/models"),
    calib_day: int = 13,
    target_hold_rate: float = 0.004,
) -> dict[str, object]:
    markov = MarkovModel.load(models_dir / "markov.joblib")
    ctx: TokenContext = joblib.load(models_dir / "token_context.joblib")
    iforest = IForestModel.load(models_dir / "iforest.joblib")

    df = pd.read_parquet(data_dir / f"day_{calib_day:02d}.parquet").sort_values(
        ["payment_id", "ts"]
    )
    m_scores: list[float] = []
    i_scores: list[float] = []
    blended: list[float] = []
    w_m, w_i = 0.6, 0.4

    for _pid, grp in df.groupby("payment_id", sort=False):
        events = grp.to_dict(orient="records")
        if not events:
            continue
        svc = str(events[0]["service_id"])
        toks = tokenize([SimpleNamespace(**e) for e in events], ctx)  # type: ignore[arg-type]
        ms, _ = markov.score(toks, service_id=svc)
        ref_dt = pd.to_datetime(events[-1]["ts"], utc=True).to_pydatetime()
        vec = _compute_vector(events, ref_dt)
        isc, _ = iforest.score(vec)
        m_scores.append(ms)
        i_scores.append(isc)
        blended.append(w_m * ms + w_i * isc)

    q = (1.0 - target_hold_rate) * 100.0
    m_thr = float(np.percentile(m_scores, q)) if m_scores else 0.995
    i_thr = float(np.percentile(i_scores, q)) if i_scores else 0.95
    c_thr = float(np.percentile(blended, q)) if blended else 0.995

    payload = {
        "version": 1,
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "calibration_day": calib_day,
        "target_hold_rate": target_hold_rate,
        "w_markov": w_m,
        "w_iforest": w_i,
        "markov_threshold": round(min(max(m_thr, 0.995), 0.999), 4),
        "iforest_threshold": round(min(max(i_thr, 0.95), 1.0), 4),
        "combined_threshold": round(min(max(c_thr, 0.95), 0.995), 4),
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
