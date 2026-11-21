"""Validates the examples in docs/CONTRACTS.md against bank/common/contracts.py."""

import json
import re
from pathlib import Path

import pytest
from pydantic import ValidationError

from bank.common.contracts import AnomalyResult, AuthorizeRequest, AuthorizeResponse, Event

DOC = Path(__file__).resolve().parents[2] / "docs" / "CONTRACTS.md"


def _example(name: str) -> dict:
    text = DOC.read_text(encoding="utf-8")
    match = re.search(rf"<!-- example:{name} -->\s*```json\n(.*?)```", text, re.DOTALL)
    assert match, f"example:{name} missing in CONTRACTS.md"
    return json.loads(match.group(1))


def test_event_example_is_valid() -> None:
    assert Event(**_example("event")).type == "APPROVED"


def test_authorize_examples_are_valid() -> None:
    AuthorizeRequest(**_example("authorize_request"))
    assert AuthorizeResponse(**_example("authorize_response")).decision == "BLOCK"


def test_baselines_example_has_hour_keys() -> None:
    data = _example("baselines")
    assert data["version"] == 1
    assert all(0 <= int(h) <= 23 for h in data["global"])


def test_amount_requires_three_decimals() -> None:
    bad = {**_example("event"), "amount_jod": "12500.5"}
    with pytest.raises(ValidationError):
        Event(**bad)


def test_ts_requires_utc_millis() -> None:
    bad = {**_example("event"), "ts": "2026-11-17T10:21:04Z"}
    with pytest.raises(ValidationError):
        Event(**bad)


def test_anomaly_result_limits_factors() -> None:
    with pytest.raises(ValidationError):
        AnomalyResult(score=0.5, is_anomalous=False, top_factors=list("abcd"), model="markov")
    assert AnomalyResult(score=0.9, is_anomalous=True, model="combined").top_factors == []
