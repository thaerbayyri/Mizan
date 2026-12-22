"""Unit tests for simulator/offline_generator.py. Owner: AI-1."""

from __future__ import annotations

import hashlib
import itertools
import json
from decimal import Decimal
from pathlib import Path

import pyarrow.parquet as pq

from simulator.offline_generator import generate_dataset

EXPECTED_STATES = [
    "CREATED",
    "VALIDATED",
    "APPROVED",
    "LIMIT_CHECKED",
    "SIGN_REQUESTED",
    "SIGNED",
    "SETTLED",
]


def _dedupe_consecutive(types: list[str]) -> list[str]:
    out: list[str] = []
    for t in types:
        if not out or out[-1] != t:
            out.append(t)
    return out


def test_generator_determinism_and_schema(tmp_path: Path) -> None:
    out_a = tmp_path / "a"
    out_b = tmp_path / "b"
    generate_dataset(days=2, seed=42, start_date="2026-11-01", out_dir=out_a)
    generate_dataset(days=2, seed=42, start_date="2026-11-01", out_dir=out_b)

    hash_a = hashlib.sha256((out_a / "day_01.parquet").read_bytes()).hexdigest()
    hash_b = hashlib.sha256((out_b / "day_01.parquet").read_bytes()).hexdigest()
    assert hash_a == hash_b

    meta = json.loads((out_a / "meta.json").read_text(encoding="utf-8"))
    assert meta["seed"] == 42
    assert "day_01" in meta["payments_per_day"]
    assert "day_02" in meta["payments_per_day"]


def test_generator_invariants_and_channel_mix(tmp_path: Path) -> None:
    out_dir = tmp_path / "sim"
    generate_dataset(days=1, seed=42, start_date="2026-11-01", out_dir=out_dir)  # Sunday

    table = pq.read_table(out_dir / "day_01.parquet")
    df = table.to_pandas()
    assert (df["is_attack"] == False).all()

    # Validate channel mix within +-3% on outgoing transfers
    created = df[(df["type"] == "CREATED") & (df["op_type"] == "outgoing_transfer")]
    shares = created["channel"].value_counts(normalize=True).to_dict()
    assert abs(shares.get("cliq", 0.0) - 0.70) <= 0.03
    assert abs(shares.get("rtgs", 0.0) - 0.20) <= 0.03
    assert abs(shares.get("swift", 0.0) - 0.10) <= 0.03

    # Spot-check chain invariants across every payment
    for _pid, grp in df.groupby("payment_id", sort=False):
        types = grp["type"].tolist()
        assert _dedupe_consecutive(types) == EXPECTED_STATES

        ts_list = grp["ts"].tolist()
        assert all(b > a for a, b in itertools.pairwise(ts_list))

        maker = grp.iloc[0]["actor_id"]
        approvers = grp[grp["type"] == "APPROVED"]["actor_id"].tolist()
        assert maker not in approvers
        assert len(set(approvers)) == len(approvers)

        amount = Decimal(grp.iloc[0]["amount_jod"])
        if grp.iloc[0]["op_type"] == "outgoing_transfer" and amount > Decimal(50_000):
            assert len(approvers) == 2
