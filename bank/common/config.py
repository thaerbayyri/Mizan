"""Environment-based configuration for bank services. Owner: SEC-4."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _default_database_url() -> str:
    env_url = os.getenv("DATABASE_URL")
    if env_url:
        return env_url
    user = os.getenv("POSTGRES_USER", "flowguard")
    password = os.getenv("POSTGRES_PASSWORD", "change-me-local-only")
    db = os.getenv("POSTGRES_DB", "flowguard")
    host = os.getenv("POSTGRES_HOST", "postgres")
    port = os.getenv("POSTGRES_PORT", "5432")
    return f"postgresql://{user}:{password}@{host}:{port}/{db}"


@dataclass(frozen=True)
class ServiceSettings:
    service_name: str
    redis_url: str
    database_url: str
    signer_mode: str
    signer_url: str
    guard_url: str
    key_path: Path
    cert_path: Path
    cert_key_path: Path
    ca_cert_path: Path
    registry_path: Path


def load_settings(default_service_name: str) -> ServiceSettings:
    """Load service configuration from environment variables."""
    service_name = os.getenv("SERVICE_NAME", default_service_name)
    secrets_dir = Path(os.getenv("SECRETS_DIR", "/run/secrets"))
    return ServiceSettings(
        service_name=service_name,
        redis_url=os.getenv("REDIS_URL", "redis://redis:6379/0"),
        database_url=_default_database_url(),
        signer_mode=os.getenv("SIGNER_MODE", "legacy"),
        signer_url=os.getenv("SIGNER_URL", "http://signer_gateway:8000"),
        guard_url=os.getenv("GUARD_URL", "https://guard_nginx:8443"),
        key_path=Path(os.getenv("SERVICE_KEY_PATH", str(secrets_dir / f"{service_name}.pem"))),
        cert_path=Path(os.getenv("SERVICE_CERT_PATH", str(secrets_dir / f"{service_name}.crt"))),
        cert_key_path=Path(
            os.getenv("SERVICE_CERT_KEY_PATH", str(secrets_dir / f"{service_name}.key"))
        ),
        ca_cert_path=Path(os.getenv("CA_CERT_PATH", str(secrets_dir / "ca.crt"))),
        registry_path=Path(os.getenv("KEY_REGISTRY_PATH", "infra/keys/registry.json")),
    )
