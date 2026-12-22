"""Unit tests for the Bank Managers & Attacker Console dashboards."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from dashboard.components.helpers import (
    format_jod,
    launch_rogue_attack,
    parse_amount_jod,
    reset_breaker,
    submit_review_action,
)
from dashboard.components.styles import (
    attack_feed_html,
    decision_bars_html,
    kpi_strip_html,
    loss_comparison_svg,
    status_badge,
)


def test_html_helpers_render_empty_and_escape_xss() -> None:
    empty_feed = attack_feed_html([])
    assert "No attack attempts launched yet" in empty_feed

    xss = '<script>alert("xss")</script>'
    pop_feed = attack_feed_html(
        [
            {
                "ts": "12:00:00.001",
                "target": "guard",
                "channel": "swift",
                "amount_jod": xss,
                "decision": "BLOCK",
                "reason": xss,
            }
        ]
    )
    assert "<script>" not in pop_feed
    assert "&lt;script&gt;" in pop_feed

    kpis = kpi_strip_html([{"label": "Loss", "icon": "!", "value": xss, "note": xss}])
    assert "<script>" not in kpis

    badge = status_badge(xss, "legacy")
    assert "<script>" not in badge

    svg = loss_comparison_svg(5000.0, 0.0)
    assert "<svg" in svg
    assert 'direction="ltr"' in svg

    bars = decision_bars_html([{"decision": "BLOCK"}, {"decision": "ALLOW"}])
    assert "BLOCK" in bars
    assert "ALLOW" in bars


def test_amount_parsing_and_formatting() -> None:
    assert format_jod("not-a-number") == "0.000 JOD"
    assert format_jod("1234.5") == "1,234.500 JOD"
    assert parse_amount_jod("75000.000") is not None
    assert parse_amount_jod("-5") is None
    assert parse_amount_jod("<script>") is None


def test_review_and_breaker_api_contracts() -> None:
    mock_resp = MagicMock(status_code=200, text="ok")
    mock_client = MagicMock()
    mock_client.__enter__.return_value.post.return_value = mock_resp

    with patch("dashboard.components.helpers.httpx.Client", return_value=mock_client):
        ok, _ = submit_review_action(7, "approve", "rev-2")
        assert ok
        call = mock_client.__enter__.return_value.post.call_args
        assert call.args[0].endswith("/review/7")
        assert call.kwargs["json"] == {
            "reviewer_id": "rev-2",
            "reviewer_role": "reviewer",
            "action": "approve",
        }

        ok2, _ = reset_breaker("op-1", scope="swift")
        assert ok2
        call2 = mock_client.__enter__.return_value.post.call_args
        assert call2.args[0].endswith("/breaker/reset")
        assert call2.kwargs["json"] == {"operator_id": "op-1", "scope": "swift"}


def test_launch_rogue_attack_branches() -> None:
    bad = launch_rogue_attack(amount_jod="abc")
    assert bad[0]["decision"] == "ERROR"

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
            target="guard", count=2, channel="swift", amount_jod="75000.000", seed=42
        )
    assert len(events) == 2
    assert all(e["decision"] == "BLOCK" for e in events)
