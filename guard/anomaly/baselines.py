"""Compute per-channel and global hourly baselines.json per docs/CONTRACTS.md §3.

Owner: AI-3 (P2-H). Uses Asia/Amman hours (0–23), business days only (Sun–Thu),
and includes zero-activity minutes in the 60 s window mean/std calculations.
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

AMMAN_TZ = ZoneInfo("Asia/Amman")
BUSINESS_WEEKDAYS = frozenset({6, 0, 1, 2, 3})  # Sun..Thu
HOUR_KEY_RE = re.compile(r"^([0-9]|1[0-9]|2[0-3])$")
STAT_KEYS = frozenset({"count_mean", "count_std", "sum_mean", "sum_std"})


def validate_baselines_schema(data: dict[str, Any]) -> None:
    """Validate *data* strictly against the frozen ``baselines.json`` contract."""
    required = {"version", "generated_at", "window_seconds", "per_channel", "global"}
    missing = required - data.keys()
    if missing:
        raise ValueError(f"baselines.json missing required keys: {sorted(missing)}")
    if data["version"] != 1:
        raise ValueError(f"baselines.json version must be 1, got {data['version']!r}")
    if not isinstance(data["generated_at"], str):
        raise TypeError("baselines.json generated_at must be a string")
    if not isinstance(data["window_seconds"], int) or isinstance(data["window_seconds"], bool):
        raise TypeError("baselines.json window_seconds must be an integer")
    if not isinstance(data["per_channel"], dict):
        raise TypeError("baselines.json per_channel must be an object")
    if not isinstance(data["global"], dict):
        raise TypeError("baselines.json global must be an object")

    def _check_hours(hours_obj: dict[str, Any], label: str) -> None:
        for hour_key, stats in hours_obj.items():
            if not isinstance(hour_key, str) or not HOUR_KEY_RE.match(hour_key):
                raise ValueError(f"{label} invalid hour key: {hour_key!r}")
            if not isinstance(stats, dict) or not STAT_KEYS.issubset(stats.keys()):
                raise ValueError(f"{label}[{hour_key}] missing required stats keys")
            for k in STAT_KEYS:
                v = stats[k]
                if not isinstance(v, (int, float)) or isinstance(v, bool):
                    raise TypeError(f"{label}[{hour_key}].{k} must be a number")

    _check_hours(data["global"], "global")
    for ch, hours_obj in data["per_channel"].items():
        if not isinstance(hours_obj, dict):
            raise TypeError(f"per_channel[{ch}] must be an object")
        _check_hours(hours_obj, f"per_channel[{ch}]")


def _hourly_stats(df: pd.DataFrame, all_minutes: pd.DatetimeIndex) -> dict[str, dict[str, float]]:
    """Aggregate count and sum per 60 s minute including zero-activity minutes."""
    if df.empty:
        counts = pd.Series(0.0, index=all_minutes)
        sums = pd.Series(0.0, index=all_minutes)
    else:
        grouped = (
            df.groupby("minute")
            .agg(count=("amount_num", "size"), sum_jod=("amount_num", "sum"))
            .reindex(all_minutes, fill_value=0.0)
        )
        counts = grouped["count"].astype(float)
        sums = grouped["sum_jod"].astype(float)

    local_hours = all_minutes.tz_convert(AMMAN_TZ).hour
    frame = pd.DataFrame({"hour": local_hours, "count": counts.values, "sum_jod": sums.values})

    out: dict[str, dict[str, float]] = {}
    for hour in range(24):
        sub = frame[frame["hour"] == hour]
        if sub.empty:
            out[str(hour)] = {
                "count_mean": 0.0,
                "count_std": 0.0,
                "sum_mean": 0.0,
                "sum_std": 0.0,
            }
        else:
            out[str(hour)] = {
                "count_mean": float(np.mean(sub["count"])),
                "count_std": float(np.std(sub["count"], ddof=0)),
                "sum_mean": float(np.mean(sub["sum_jod"])),
                "sum_std": float(np.std(sub["sum_jod"], ddof=0)),
            }
    return out


def compute_baselines(df: pd.DataFrame, *, generated_at: str | None = None) -> dict[str, Any]:
    """Compute ``baselines.json`` dictionary from event DataFrame."""
    work = df.copy()
    if "type" in work.columns:
        created = work[work["type"] == "CREATED"]
        if not created.empty:
            work = created.copy()

    work["ts"] = pd.to_datetime(work["ts"], utc=True)
    work["local_ts"] = work["ts"].dt.tz_convert(AMMAN_TZ)
    work = work[work["local_ts"].dt.day_of_week.isin(BUSINESS_WEEKDAYS)].copy()

    if work.empty:
        empty_hours = {
            str(h): {"count_mean": 0.0, "count_std": 0.0, "sum_mean": 0.0, "sum_std": 0.0}
            for h in range(24)
        }
        result: dict[str, Any] = {
            "version": 1,
            "generated_at": generated_at or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "window_seconds": 60,
            "per_channel": {},
            "global": empty_hours,
        }
        validate_baselines_schema(result)
        return result

    work["amount_num"] = work["amount_jod"].astype(float)
    work["minute"] = work["ts"].dt.floor("min")

    # Build complete minute index covering all business days present in the data.
    biz_dates = sorted(work["local_ts"].dt.date.unique())
    minute_ranges = []
    for d in biz_dates:
        start_local = pd.Timestamp(d.year, d.month, d.day, 0, 0, tz=AMMAN_TZ)
        end_local = start_local + pd.Timedelta(hours=23, minutes=59)
        minute_ranges.append(pd.date_range(start_local, end_local, freq="min").tz_convert("UTC"))
    all_minutes = minute_ranges[0]
    for mr in minute_ranges[1:]:
        all_minutes = all_minutes.union(mr)

    per_channel: dict[str, dict[str, dict[str, float]]] = {}
    for ch in sorted(work["channel"].dropna().unique()):
        ch_df = work[work["channel"] == ch]
        per_channel[str(ch)] = _hourly_stats(ch_df, all_minutes)

    result = {
        "version": 1,
        "generated_at": generated_at or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "window_seconds": 60,
        "per_channel": per_channel,
        "global": _hourly_stats(work, all_minutes),
    }
    validate_baselines_schema(result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Compute baselines.json from simulated days")
    parser.add_argument("--data", default="data/sim", help="Directory with day_XX.parquet files")
    parser.add_argument("--train", default="1-12", help="Day range, e.g. 1-12")
    parser.add_argument("--out", default="guard/anomaly/models/baselines.json")
    args = parser.parse_args()

    start_s, end_s = args.train.split("-", 1)
    days = list(range(int(start_s), int(end_s) + 1))
    data_dir = Path(args.data)
    frames = [pd.read_parquet(data_dir / f"day_{d:02d}.parquet") for d in days]
    df = pd.concat(frames, ignore_index=True)

    result = compute_baselines(df)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    swift_10 = result.get("per_channel", {}).get("swift", {}).get("10")
    if swift_10:
        thr = swift_10["sum_mean"] + 4.0 * swift_10["sum_std"]
        print(f"Saved {out_path} | example swift@10:00 dynamic cap = {thr:,.2f} JOD")
    else:
        print(f"Saved {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
