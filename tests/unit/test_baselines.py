"""Unit tests for guard/anomaly/baselines.py (P2-H)."""

from __future__ import annotations

import pandas as pd

from guard.anomaly.baselines import compute_baselines, validate_baselines_schema


def test_baselines_schema_and_determinism() -> None:
    df = pd.DataFrame(
        [
            {
                "type": "CREATED",
                "channel": "swift",
                "amount_jod": "1000.000",
                "ts": pd.Timestamp("2026-11-15T07:10:00Z"),  # Sun 10:10 Amman
            },
            {
                "type": "CREATED",
                "channel": "swift",
                "amount_jod": "3000.000",
                "ts": pd.Timestamp("2026-11-15T07:11:00Z"),  # Sun 10:11 Amman
            },
        ]
    )
    b1 = compute_baselines(df, generated_at="2026-11-22T00:00:00Z")
    b2 = compute_baselines(df, generated_at="2026-11-22T00:00:00Z")
    validate_baselines_schema(b1)
    assert b1 == b2
    assert b1["version"] == 1
    assert b1["window_seconds"] == 60
    # Zero-activity minutes at hour 3 must be present and zero.
    assert b1["per_channel"]["swift"]["3"]["count_mean"] == 0.0
    # Hour 10 has 60 minutes, total sum = 4000 -> mean = 4000/60.
    assert abs(b1["per_channel"]["swift"]["10"]["sum_mean"] - (4000.0 / 60.0)) < 1e-6


def test_baselines_handles_friday_only_empty() -> None:
    df = pd.DataFrame(
        [
            {
                "type": "CREATED",
                "channel": "swift",
                "amount_jod": "5000.000",
                "ts": pd.Timestamp("2026-11-20T07:10:00Z"),  # Friday (weekend in Jordan)
            }
        ]
    )
    b = compute_baselines(df, generated_at="2026-11-22T00:00:00Z")
    validate_baselines_schema(b)
    assert b["global"]["10"]["count_mean"] == 0.0
