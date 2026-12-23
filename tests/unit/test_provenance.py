"""Unit tests for guard/provenance.py and guard/attestor.py (P2-C)."""

from __future__ import annotations

import httpx
import pytest

from guard.attestor import DockerAttestor
from guard.policies import load_policy
from guard.provenance import trusted

POLICY = load_policy("guard/policies.yaml")
LOCK = {"payments_svc": ["sha256:aaa111"], "payroll_svc": ["sha256:bbb222"]}


class FakeAttestor:
    def __init__(self, mapping: dict[str, str | None]) -> None:
        self._mapping = mapping

    def image_for_ip(self, ip: str) -> str | None:
        return self._mapping.get(ip)


def test_trusted_happy_path() -> None:
    att = FakeAttestor({"172.20.0.10": "sha256:aaa111"})
    res = trusted("payments_svc", "172.20.0.10", "outgoing_transfer", POLICY, LOCK, att)
    assert res.ok is True
    assert res.reasons == []


def test_unknown_cn_blocked() -> None:
    att = FakeAttestor({"172.20.0.10": "sha256:aaa111"})
    res = trusted("rogue", "172.20.0.10", "outgoing_transfer", POLICY, LOCK, att)
    assert res.ok is False
    assert "UNTRUSTED_SOURCE" in res.reasons


def test_wrong_image_blocked() -> None:
    att = FakeAttestor({"172.20.0.99": "sha256:deadbeef"})
    res = trusted("payments_svc", "172.20.0.99", "outgoing_transfer", POLICY, LOCK, att)
    assert res.ok is False
    assert "UNTRUSTED_SOURCE" in res.reasons


def test_attestor_none_fail_closed() -> None:
    att = FakeAttestor({"172.20.0.10": None})
    res = trusted("payments_svc", "172.20.0.10", "outgoing_transfer", POLICY, LOCK, att)
    assert res.ok is False
    assert "UNTRUSTED_SOURCE" in res.reasons


def test_op_not_allowed() -> None:
    att = FakeAttestor({"172.20.0.10": "sha256:aaa111"})
    res = trusted("payments_svc", "172.20.0.10", "salary_batch", POLICY, LOCK, att)
    assert res.ok is False
    assert "OP_NOT_ALLOWED" in res.reasons


def test_image_check_off_forbidden_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PROVENANCE_IMAGE_CHECK", "off")
    monkeypatch.setenv("ENV", "production")
    with pytest.raises(RuntimeError, match="forbidden"):
        trusted("payments_svc", "172.20.0.10", "outgoing_transfer", POLICY, LOCK, None)


def test_docker_attestor_parses_bank_net_ip_and_fails_closed() -> None:
    valid_digest = "sha256:" + "a" * 64

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/containers/json":
            return httpx.Response(
                200,
                json=[
                    {
                        "ImageID": valid_digest,
                        "NetworkSettings": {"Networks": {"bank_net": {"IPAddress": "172.20.0.10"}}},
                    }
                ],
            )
        return httpx.Response(500)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    att = DockerAttestor("http://docker-proxy:2375", client=client)
    assert att.image_for_ip("172.20.0.10") == valid_digest
    assert att.image_for_ip("172.20.0.99") is None

    def failing_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down", request=request)

    att_down = DockerAttestor(
        "http://docker-proxy:2375",
        client=httpx.Client(transport=httpx.MockTransport(failing_handler)),
    )
    assert att_down.image_for_ip("172.20.0.10") is None
