"""Stub anomaly scorer, always not anomalous, until models are ready. Owner: AI-3.

See docs/SPEC.md §5.7 and docs/CONTRACTS.md §4.
"""

from __future__ import annotations

from bank.common.contracts import AnomalyResult, AuthorizeRequest, Event


def score(req: AuthorizeRequest, history: list[Event]) -> AnomalyResult:
    """Return a neutral non-anomalous result until real models are loaded."""
    del req, history
    return AnomalyResult(score=0.0, is_anomalous=False, top_factors=[], model="stub")
