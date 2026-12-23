"""Unit tests for simulator/attacks/scenarios.py (P3-E)."""

from __future__ import annotations

from decimal import Decimal

from simulator.attacks.scenarios import generate_collusion_chains, generate_smurfing_burst


def test_smurfing_burst_structure() -> None:
    events = generate_smurfing_burst(count=15, seed=42)
    assert len(events) == 15
    for ev in events:
        amt = Decimal(ev["amount_jod"])
        assert Decimal(47_000) <= amt <= Decimal(49_900)
        assert ev["type"] == "CREATED"
        assert ev["channel"] == "swift"


def test_collusion_chains_structure() -> None:
    chains = generate_collusion_chains(count=10, seed=42)
    assert len(chains) == 10
    for ch in chains:
        assert [e["type"] for e in ch] == ["CREATED", "VALIDATED", "APPROVED", "LIMIT_CHECKED"]
        assert ch[0]["actor_id"] != ch[2]["actor_id"]
        assert ch[0]["beneficiary_id"].startswith("ben-attacker-collude-")
