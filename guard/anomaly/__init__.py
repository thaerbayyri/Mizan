"""Anomaly interface: AnomalyResult and score(). Owner: AI-3.

See docs/SPEC.md §5.7, docs/CONTRACTS.md §4, and P0-H.
"""

from __future__ import annotations

import logging
import os
import threading
from collections.abc import Callable

from bank.common.contracts import AnomalyResult, AuthorizeRequest, Event
from guard.anomaly import stub

logger = logging.getLogger(__name__)

ScorerFn = Callable[[AuthorizeRequest, list[Event]], AnomalyResult]

_LOCK = threading.RLock()
MODEL_DEGRADED: bool = False
_ACTIVE_SCORER: ScorerFn = stub.score
_ACTIVE_BACKEND: str = "stub"
_INITIALIZED: bool = False


def _load_backend(backend: str | None = None) -> tuple[ScorerFn, str, bool]:
    """Resolve scorer backend from *backend* or ``ANOMALY_BACKEND`` env var."""
    selected = (backend if backend is not None else os.getenv("ANOMALY_BACKEND", "stub")).strip()
    if selected == "stub" or selected == "":
        return stub.score, "stub", False
    if selected == "combined":
        try:
            from guard.anomaly import combined

            combined.load_models()
            return combined.score, "combined", False
        except Exception:
            logger.exception(
                "Failed to load combined anomaly backend; falling back to stub (degraded)."
            )
            return stub.score, "stub", True
    logger.warning(
        "Unknown ANOMALY_BACKEND=%r; falling back to stub (degraded).",
        selected,
    )
    return stub.score, "stub", True


def reload_backend(backend: str | None = None) -> str:
    """Reload the active anomaly backend and update ``MODEL_DEGRADED``."""
    global _ACTIVE_SCORER, _ACTIVE_BACKEND, MODEL_DEGRADED, _INITIALIZED
    with _LOCK:
        _ACTIVE_SCORER, _ACTIVE_BACKEND, MODEL_DEGRADED = _load_backend(backend)
        _INITIALIZED = True
        return _ACTIVE_BACKEND


def score(req: AuthorizeRequest, history: list[Event]) -> AnomalyResult:
    """Score an authorization request against its event history.

    Any exception raised by the active scorer is caught and converted to a
    HOLD-style ``AnomalyResult`` (``model="error"``, ``is_anomalous=True``) so
    the guard never silently ALLOWs on a model error.
    """
    if not _INITIALIZED:
        reload_backend()
    scorer = _ACTIVE_SCORER
    try:
        return scorer(req, history)
    except Exception:
        logger.exception("Anomaly scorer failed for payment_id=%s", req.payment_id)
        return AnomalyResult(
            score=1.0,
            is_anomalous=True,
            top_factors=["Model evaluation failed"],
            model="error",
        )


__all__ = ["MODEL_DEGRADED", "AnomalyResult", "reload_backend", "score"]
