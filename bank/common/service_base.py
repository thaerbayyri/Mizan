"""FastAPI app factory shared by mock bank services. Owner: SEC-4."""

from __future__ import annotations

import json
import logging
import uuid
from typing import Any

import httpx
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from bank.common.bus import create_redis, ping_redis, publish
from bank.common.clock import now_iso_ms
from bank.common.config import ServiceSettings, load_settings
from bank.common.contracts import Event
from bank.common.db import ping_db
from bank.common.signing import load_private_key, sign_event


class JsonLogFormatter(logging.Formatter):
    """Structured JSON log formatter including payment_id and trace_id."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": now_iso_ms(),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
            "payment_id": getattr(record, "payment_id", None),
            "trace_id": getattr(record, "trace_id", None),
        }
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def configure_json_logging(level: int = logging.INFO) -> logging.Logger:
    """Configure root logger for structured JSON output."""
    handler = logging.StreamHandler()
    handler.setFormatter(JsonLogFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)
    return logging.getLogger("flowguard.bank")


def build_and_emit(
    *,
    redis_client: Any,
    private_key: Any,
    payment_id: str,
    event_type: str,
    service_id: str,
    actor_id: str,
    op_type: str,
    channel: str,
    amount_jod: str,
    beneficiary_id: str,
    account_id: str,
    payload: dict[str, Any] | None = None,
) -> Event:
    """Construct, sign, and publish an event to the Redis Streams bus."""
    unsigned = Event(
        event_id=str(uuid.uuid4()),
        payment_id=payment_id,
        type=event_type,  # type: ignore[arg-type]
        service_id=service_id,
        actor_id=actor_id,
        op_type=op_type,  # type: ignore[arg-type]
        channel=channel,  # type: ignore[arg-type]
        amount_jod=amount_jod,
        beneficiary_id=beneficiary_id,
        account_id=account_id,
        ts=now_iso_ms(),
        payload=payload or {},
        sig="",
    )
    signed = sign_event(unsigned, private_key)
    publish(redis_client, signed)
    return signed


def create_mtls_client(settings: ServiceSettings, *, timeout: float = 10.0) -> httpx.Client:
    """Create an httpx client configured with the service's mTLS cert.

    In ``guarded`` mode, fails closed if mTLS certificates or CA are missing.
    """
    if (
        settings.cert_path.exists()
        and settings.cert_key_path.exists()
        and settings.ca_cert_path.exists()
    ):
        return httpx.Client(
            cert=(str(settings.cert_path), str(settings.cert_key_path)),
            verify=str(settings.ca_cert_path),
            timeout=timeout,
        )
    if settings.signer_mode == "guarded":
        raise RuntimeError(f"mTLS certificates missing for {settings.service_name} in guarded mode")
    return httpx.Client(timeout=timeout)


def create_service_app(default_service_name: str, *, title: str | None = None) -> FastAPI:
    """Build a FastAPI app with settings, Redis client, private key, and ``/health``."""
    settings = load_settings(default_service_name)
    logger = configure_json_logging()
    app = FastAPI(title=title or settings.service_name)
    app.state.settings = settings
    app.state.logger = logger
    app.state.redis = create_redis(settings.redis_url)
    app.state.private_key = (
        load_private_key(settings.key_path) if settings.key_path.exists() else None
    )

    @app.get("/health")
    def health() -> JSONResponse:
        redis_ok = ping_redis(app.state.redis)
        db_ok = ping_db(settings.database_url)
        status = 200 if (redis_ok and db_ok) else 503
        return JSONResponse(
            status_code=status,
            content={
                "status": "ok" if status == 200 else "degraded",
                "service": settings.service_name,
                "redis": redis_ok,
                "postgres": db_ok,
            },
        )

    return app
