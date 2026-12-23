"""Unit tests for the Bank Managers & Attacker Console dashboards."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from dashboard.components.helpers import (
    fetch_breaker_state,
    fetch_decisions,
    fetch_signer_stats,
    format_jod,
    launch_rogue_attack,
    parse_amount_jod,
    reset_breaker,
    sanitize_url,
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
    assert "<table" in pop_feed

    kpis = kpi_strip_html(
        [{"label": "Loss", "icon": "!", "value": xss, "note": xss, "color": 'red" onclick="x()'}]
    )
    assert "<script>" not in kpis
    assert "onclick=" not in kpis

    badge = status_badge(xss, "legacy")
    assert "<script>" not in badge
    assert 'role="status"' not in badge

    freeze_badge = status_badge("GLOBAL_FROZEN", "freeze")
    assert "fg-badge-freeze" in freeze_badge


def test_url_sanitization_blocks_xss_schemes() -> None:
    assert sanitize_url("http://localhost:8502") == "http://localhost:8502"
    assert sanitize_url("https://example.com/app") == "https://example.com/app"
    assert sanitize_url("javascript:alert(1)") == "#"
    assert sanitize_url("data:text/html,<script>alert(1)</script>") == "#"
    assert sanitize_url('" onclick="alert(1)') == "#"


def test_loss_svg_and_decision_bars_honesty() -> None:
    svg_zero = loss_comparison_svg(5000.0, 0.0)
    assert "<svg" in svg_zero
    assert 'height="0"' in svg_zero
    assert "var(--fg-allow)" in svg_zero

    svg_loss = loss_comparison_svg(5000.0, 125.5)
    assert "125.500 JOD" in svg_loss
    assert svg_loss.count("var(--fg-block)") >= 2

    # Must not crash on NaN / inf
    svg_nan = loss_comparison_svg(float("nan"), float("inf"))
    assert "<svg" in svg_nan
    assert "0.000 JOD" in svg_nan

    # Non-decision rows (REVIEW, BREAKER_RESET) must be excluded from decision bars
    bars = decision_bars_html(
        [
            {"decision": "BLOCK"},
            {"decision": "ALLOW"},
            {"decision": "REVIEW"},
            {"decision": "BREAKER_RESET"},
        ]
    )
    assert "2 decisions" in bars
    assert 'role="progressbar"' in bars


def test_amount_parsing_and_formatting() -> None:
    assert format_jod("not-a-number") == "0.000 JOD"
    assert format_jod("NaN") == "0.000 JOD"
    assert format_jod("Infinity") == "0.000 JOD"
    assert format_jod("1234.5") == "1,234.500 JOD"
    assert parse_amount_jod("75000.000") is not None
    assert parse_amount_jod("0.001") is not None
    assert parse_amount_jod("0.0001") is None
    assert parse_amount_jod("-5") is None
    assert parse_amount_jod("<script>") is None


def test_fetch_helpers_report_errors_honestly() -> None:
    with patch("dashboard.components.helpers._mtls_client") as mock_cli:
        mock_cli.return_value.__enter__.return_value.get.side_effect = OSError("conn refused")
        stats, err1 = fetch_signer_stats()
        assert stats is None and err1 is not None
        decs, err2 = fetch_decisions()
        assert decs == [] and err2 is not None
        cb, err3 = fetch_breaker_state()
        assert cb is None and err3 is not None


def test_review_and_breaker_api_contracts() -> None:
    mock_resp = MagicMock(status_code=200)
    mock_resp.json.return_value = {"status": "pending", "approvals": 1, "required_approvals": 2}
    mock_client = MagicMock()
    mock_client.__enter__.return_value.post.return_value = mock_resp

    with patch("dashboard.components.helpers._mtls_client", return_value=mock_client):
        ok, msg = submit_review_action(7, "approve", "rev-2")
        assert ok
        assert "1/2" in msg
        call = mock_client.__enter__.return_value.post.call_args
        assert call.args[0].endswith("/review/7")
        assert call.kwargs["json"] == {
            "reviewer_id": "rev-2",
            "action": "approve",
        }

        mock_resp.json.return_value = {"status": "pending", "scope": "swift"}
        ok2, _ = reset_breaker("op-1", scope="swift")
        assert ok2
        call2 = mock_client.__enter__.return_value.post.call_args
        assert call2.args[0].endswith("/breaker/reset")
        assert call2.kwargs["json"] == {"operator_id": "op-1", "scope": "swift"}


def test_launch_rogue_attack_branches() -> None:
    bad = launch_rogue_attack(amount_jod="abc")
    assert bad[0]["decision"] == "ERROR"

    bad_tiny = launch_rogue_attack(amount_jod="0.0001")
    assert bad_tiny[0]["decision"] == "ERROR"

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

    with patch("dashboard.components.rogue_client.httpx.Client", return_value=mock_client):
        events = launch_rogue_attack(
            target="guard", count=2, channel="swift", amount_jod="75000.000", seed=42
        )
    assert len(events) == 2
    assert all(e["decision"] == "BLOCK" for e in events)

    # HTTP 200 from guard without a decision must NOT be misclassified as SIGNED
    mock_resp.json.return_value = {"upstream_status": 200, "response": {"status": "ok"}}
    with patch("dashboard.components.rogue_client.httpx.Client", return_value=mock_client):
        events2 = launch_rogue_attack(
            target="guard", count=1, channel="swift", amount_jod="75000.000", seed=42
        )
    assert events2[0]["decision"] == "ERROR"
