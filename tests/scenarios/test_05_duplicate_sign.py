"""Scenario 05: Duplicate sign request claim returns False."""

from __future__ import annotations

from uuid import uuid4

import fakeredis
import pytest

from guard.idempotency import claim


@pytest.mark.scenario
def test_05_duplicate_sign_request() -> None:
    r = fakeredis.FakeRedis(decode_responses=True)
    pid = str(uuid4())
    assert claim(pid, r) is True
    assert claim(pid, r) is False
