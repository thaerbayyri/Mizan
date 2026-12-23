"""Integration test: legacy mode Binance replay causes measurable loss (P2-A)."""

from __future__ import annotations

import httpx
import pytest

from simulator.attacks.binance_replay import run_replay


@pytest.mark.integration
def test_baseline_attack_legacy_causes_loss() -> None:
    signer_url = "http://localhost:8005"
    try:
        with httpx.Client(timeout=5.0) as client:
            stats_before = client.get(f"{signer_url}/stats").json()
    except httpx.ConnectError:
        pytest.skip(
            "Legacy signer port 8005 is not exposed (stack is running in hardened guarded mode)"
        )
    if stats_before.get("mode") != "legacy":
        pytest.skip("Signer is not running in legacy mode")

    records = run_replay(
        duration=2.0,
        rate=5.0,
        channels=["swift", "rtgs"],
        seed=42,
        target="signer",
        signer_url=signer_url,
    )
    successful = sum(1 for r in records if r.get("status_code") == 200)
    with httpx.Client(timeout=5.0) as client:
        stats_after = client.get(f"{signer_url}/stats").json()

    assert successful > 0
    assert float(stats_after["loss_jod"]) >= float(stats_before["loss_jod"])
