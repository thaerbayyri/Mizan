"""Shared pytest fixtures. Owner: SEC-4."""

from pathlib import Path

import pytest
import yaml

POLICY_PATH = Path(__file__).resolve().parents[1] / "guard" / "policies.yaml"


@pytest.fixture
def fake_redis():
    fakeredis = pytest.importorskip("fakeredis")
    return fakeredis.FakeRedis(decode_responses=True)


@pytest.fixture
def policy() -> dict:
    if not POLICY_PATH.exists():
        pytest.skip("guard/policies.yaml missing")
    return yaml.safe_load(POLICY_PATH.read_text(encoding="utf-8"))
