"""Unit tests for the Bank Managers & Attacker Console dashboards."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from dashboard.components.helpers import launch_rogue_attack
from dashboard.components.styles import (
    attack_feed_html,
    decision_bars_html,
    kpi_strip_html,
    loss_comparison_svg,
)


def test_html_helpers_render_empty_and_populated() -> None:
    empty_feed = attack_feed_html([])
    assert "No attack attempts launched yet" in empty_feed

    pop_feed = attack_feed_html(
        [
            {
                "ts": "12:00:00.001",
                "target": "guard",
                "channel": "swift",
                "amount_jod": "75000.000",
                "decision": "BLOCK",
                "reason": "Untrusted source",
            }
        ]
    )
    assert "BLOCK" in pop_feed
    assert "Untrusted source" in pop_feed

    kpis = kpi_strip_html([{"label": "Loss", "icon": "!", "value": "0.000 JOD", "note": "ok"}])
    assert "0.000 JOD" in kpis

    svg = loss_comparison_svg(5000.0, 0.0)
    assert "<svg" in svg
    assert 'direction="ltr"' in svg

    bars = decision_bars_html([{"decision": "BLOCK"}, {"decision": "ALLOW"}])
    assert "BLOCK" in bars
    assert "ALLOW" in bars


def test_launch_rogue_attack_parses_guard_block() -> None:
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "upstream_status": 200,
        "response": {
            "decision": "BLOCK",
            "reason_codes": ["UNTRUSTED_SOURCE"],
            "reasons_en": ["Untrusted source image"],
        },
    }
    mock_client = MagicMock()
    mock_client.__enter__.return_value.post.return_value = mock_resp

    with patch("dashboard.components.helpers.httpx.Client", return_value=mock_client):
        events = launch_rogue_attack(
            target="guard",
            count=2,
            channel="swift",
            amount_jod="75000.000",
            seed=42,
        )

    assert len(events) == 2
    assert all(e["decision"] == "BLOCK" for e in events)
    assert all("Untrusted source image" in e["reason"] for e in events)
