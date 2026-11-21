"""The shared Docker placeholder reports which service it stands in for."""

import importlib


def test_health_reports_service_name(monkeypatch) -> None:
    monkeypatch.setenv("SERVICE_NAME", "payments_svc")
    module = importlib.reload(importlib.import_module("infra.docker.placeholder"))
    assert module.health() == {"service": "payments_svc", "status": "placeholder"}
    assert any(route.path == "/health" for route in module.app.routes)
