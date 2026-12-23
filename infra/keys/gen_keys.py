"""Generates Ed25519 key pairs and infra/keys/registry.json. Owner: SEC-2.

See docs/SPEC.md §3 and P0-D.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_KEYS_DIR = REPO_ROOT / "infra" / "secrets" / "keys"
DEFAULT_REGISTRY_PATH = REPO_ROOT / "infra" / "keys" / "registry.json"

SERVICES: tuple[str, ...] = (
    "payments_svc",
    "approvals_svc",
    "limits_svc",
    "payroll_svc",
    "guard",
    "signer_gateway",
)


def _chmod_600(path: Path) -> None:
    """Restrict private key file permissions to owner read/write where supported."""
    try:
        os.chmod(path, 0o600)
    except OSError:
        # Windows ACLs may ignore POSIX mode bits; best-effort for cross-platform safety.
        pass


def _load_or_generate_key(key_path: Path, *, force: bool) -> Ed25519PrivateKey:
    """Load an existing Ed25519 private key, or generate and persist a new one."""
    if key_path.exists() and not force:
        loaded = serialization.load_pem_private_key(key_path.read_bytes(), password=None)
        if not isinstance(loaded, Ed25519PrivateKey):
            raise ValueError(f"Expected Ed25519 private key at {key_path}")
        _chmod_600(key_path)
        return loaded

    private_key = Ed25519PrivateKey.generate()
    pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    key_path.parent.mkdir(parents=True, exist_ok=True)
    key_path.write_bytes(pem)
    _chmod_600(key_path)
    return private_key


def _raw_public_key_b64(private_key: Ed25519PrivateKey) -> str:
    """Encode raw 32-byte Ed25519 public key as base64 string."""
    raw = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return base64.b64encode(raw).decode("ascii")


def generate_keys(
    keys_dir: Path = DEFAULT_KEYS_DIR,
    registry_path: Path = DEFAULT_REGISTRY_PATH,
    *,
    force: bool = False,
) -> dict[str, str]:
    """Generate Ed25519 key pairs for all services and write the public key registry."""
    keys_dir.mkdir(parents=True, exist_ok=True)
    registry: dict[str, str] = {}

    for service_id in SERVICES:
        key_path = keys_dir / f"{service_id}.pem"
        private_key = _load_or_generate_key(key_path, force=force)
        registry[service_id] = _raw_public_key_b64(private_key)

    registry_path.parent.mkdir(parents=True, exist_ok=True)
    registry_path.write_text(
        json.dumps(registry, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    # =========================================================================
    # INTENTIONAL FOR ATTACK SIMULATION / HACKATHON DEMO ONLY:
    # Copy payments_svc's private key into stolen/ so the rogue container can
    # simulate stolen credentials (Scenario 1: Binance-style replay attack).
    # NEVER do this in any real environment. infra/secrets/ is gitignored.
    # =========================================================================
    stolen_dir = keys_dir / "stolen"
    stolen_dir.mkdir(parents=True, exist_ok=True)
    stolen_key = stolen_dir / "payments_svc.pem"
    src_key = keys_dir / "payments_svc.pem"
    if not stolen_key.exists() or force:
        shutil.copyfile(src_key, stolen_key)
        _chmod_600(stolen_key)

    return registry


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Ed25519 keys for Flow Guard services.")
    parser.add_argument("--keys-dir", type=Path, default=DEFAULT_KEYS_DIR)
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY_PATH)
    parser.add_argument("--force", action="store_true", help="Rotate existing keys.")
    args = parser.parse_args()

    registry = generate_keys(args.keys_dir, args.registry, force=args.force)
    print(f"Generated/verified {len(registry)} service keys -> {args.registry}")


if __name__ == "__main__":
    main()
