"""Unit tests for Markov tokenization and sequence scoring. Owner: AI-2."""

from __future__ import annotations

import json
import time
from pathlib import Path

from bank.common.contracts import Event
from guard.anomaly.markov import MarkovModel
from guard.anomaly.tokens import TokenContext, tokenize

FIXTURE_PATH = Path(__file__).resolve().parents[1] / "fixtures" / "sample_events.json"


def _load_fixture() -> tuple[list[list[Event]], list[list[Event]], TokenContext]:
    data = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    normal_chains = [[Event(**e) for e in p["events"]] for p in data["payments"]]
    collusion_chains = [
        [Event(**e) for e in a["events"]] for a in data["anomalies"] if a["label"] == "collusion"
    ]
    known_pairs: set[tuple[str, str]] = set()
    known_bens: set[str] = set()
    for maker, checkers in data["maker_checker_pairs"].items():
        for chk in checkers:
            known_pairs.add((maker, chk))
    for chain in normal_chains:
        known_bens.add(chain[0].beneficiary_id)
    return normal_chains, collusion_chains, TokenContext(known_pairs, known_bens)


def _train_model(normal_chains: list[list[Event]], ctx: TokenContext) -> MarkovModel:
    by_service: dict[str, list[list[str]]] = {}
    for chain in normal_chains:
        svc = chain[0].service_id
        by_service.setdefault(svc, []).append(tokenize(chain, ctx))
    return MarkovModel(alpha=1.0).fit(by_service)


def test_collusion_scores_higher_than_normal_and_factors_are_arabic(tmp_path: Path) -> None:
    normal_chains, collusion_chains, ctx = _load_fixture()
    model = _train_model(normal_chains, ctx)

    normal_raw = [model.score_raw(tokenize(c, ctx)) for c in normal_chains]
    max_normal = max(normal_raw)
    for chain in collusion_chains:
        toks = tokenize(chain, ctx)
        assert model.score_raw(toks) > max_normal
        pct, factors = model.score(toks)
        assert pct >= 0.99
        assert 1 <= len(factors) <= 2
        for f in factors:
            assert "|" not in f and "=" not in f

    # Determinism
    sample_toks = tokenize(collusion_chains[0], ctx)
    assert model.score(sample_toks) == model.score(sample_toks)

    # Save / load round trip
    model_path = tmp_path / "markov.joblib"
    model.save(model_path)
    loaded = MarkovModel.load(model_path)
    assert loaded.score(sample_toks) == model.score(sample_toks)


def test_markov_latency_under_two_ms() -> None:
    normal_chains, collusion_chains, ctx = _load_fixture()
    model = _train_model(normal_chains, ctx)
    toks = tokenize(collusion_chains[0], ctx)

    # Warm up
    model.score(toks)
    start = time.perf_counter()
    model.score(toks)
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    assert elapsed_ms < 2.0, f"markov score took {elapsed_ms:.3f} ms"
