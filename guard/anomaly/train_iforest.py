"""Train IsolationForest anomaly model on simulated days 1–12. Owner: AI-3 (P2-H)."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from guard.anomaly.features import FEATURES, _compute_vector
from guard.anomaly.iforest import IForestModel


def _parse_day_range(spec: str) -> list[int]:
    if "-" in spec:
        start_s, end_s = spec.split("-", 1)
        return list(range(int(start_s), int(end_s) + 1))
    return [int(x.strip()) for x in spec.split(",") if x.strip()]


def build_minute_features_df(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate parquet event rows into per-(service_id, minute) feature vectors."""
    work = df.copy()
    work["ts"] = pd.to_datetime(work["ts"], utc=True)
    work["minute_epoch"] = (work["ts"].astype("int64") // 10**9 // 60) * 60
    rows: list[np.ndarray] = []
    index: list[tuple[str, int]] = []
    for (svc, minute_epoch), grp in work.groupby(["service_id", "minute_epoch"], sort=True):
        recs = grp[
            ["service_id", "amount_jod", "beneficiary_id", "op_type", "channel", "actor_id"]
        ].to_dict(orient="records")
        ref_dt = datetime.fromtimestamp(int(minute_epoch), tz=UTC)
        rows.append(_compute_vector(recs, ref_dt))
        index.append((str(svc), int(minute_epoch)))
    mi = pd.MultiIndex.from_tuples(index, names=["service_id", "minute"])
    return pd.DataFrame(rows, index=mi, columns=FEATURES)


def main() -> int:
    parser = argparse.ArgumentParser(description="Train IsolationForest model on simulated days")
    parser.add_argument("--data", default="data/sim", help="Directory with day_XX.parquet files")
    parser.add_argument("--train", default="1-12", help="Training day range, e.g. 1-12")
    parser.add_argument("--out", default="guard/anomaly/models", help="Output models directory")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    data_dir = Path(args.data)
    out_dir = Path(args.out)
    days = _parse_day_range(args.train)

    frames = [pd.read_parquet(data_dir / f"day_{d:02d}.parquet") for d in days]
    df = pd.concat(frames, ignore_index=True)

    feat_df = build_minute_features_df(df)
    model = IForestModel(n_estimators=200, random_state=args.seed).fit(feat_df)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "iforest.joblib"
    model.save(out_path)
    print(f"Saved {out_path} (rows={len(feat_df)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
