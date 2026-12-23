"""Unit tests for the anomaly interface and stub scorer. Owner: AI-3."""

from __future__ import annotations

import time

import pytest

from bank.common.contracts import AnomalyResult, AuthorizeRequest
from guard import anomaly


def _req() -> AuthorizeRequest:
    return AuthorizeRequest(
        payment_id="a3c1f7b2-91d4-4e0a-8f55-2b6c7d8e9f01",
        op_type="outgoing_transfer",
        channel="swift",
        amount_jod="12500.000",
        service_id="payments_svc",
    )


def test_stub_returns_valid_non_anomalous_result(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANOMALY_BACKEND", "stub")
    backend = anomaly.reload_backend()
    assert backend == "stub"
    assert anomaly.MODEL_DEGRADED is False

    result = anomaly.score(_req(), [])
    assert isinstance(result, AnomalyResult)
    assert result.score == 0.0
    assert result.is_anomalous is False
    assert result.model == "stub"
    assert result.top_factors == []


def test_wrapper_converts_exception_to_hold_result(monkeypatch: pytest.MonkeyPatch) -> None:
    def _boom(req: AuthorizeRequest, history: list) -> AnomalyResult:
        raise RuntimeError("model exploded")

    monkeypatch.setattr(anomaly, "_INITIALIZED", True)
    monkeypatch.setattr(anomaly, "_ACTIVE_SCORER", _boom)

    result = anomaly.score(_req(), [])
    assert result.score == 1.0
    assert result.is_anomalous is True
    assert result.model == "error"
    assert result.top_factors == ["Model evaluation failed"]


def test_combined_backend_missing_falls_back_and_sets_degraded(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    monkeypatch.setenv("ANOMALY_BACKEND", "combined")
    monkeypatch.setenv("ANOMALY_MODELS_DIR", str(tmp_path / "missing_models"))
    backend = anomaly.reload_backend()
    assert backend == "stub"
    assert anomaly.MODEL_DEGRADED is True

    result = anomaly.score(_req(), [])
    assert result.is_anomalous is False
    assert result.model == "stub"


def test_stub_latency_under_one_ms(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANOMALY_BACKEND", "stub")
    anomaly.reload_backend()
    req = _req()
    # Warm up
    anomaly.score(req, [])

    start = time.perf_counter()
    anomaly.score(req, [])
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    assert elapsed_ms < 1.0, f"stub score took {elapsed_ms:.3f} ms"
