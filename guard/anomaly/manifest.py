"""SHA-256 integrity manifest helpers for joblib model artifacts. Owner: AI-3."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

MANIFEST_FILENAME = "manifest.sha256.json"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def update_manifest(models_dir: Path, artifact_path: Path) -> dict[str, str]:
    """Record or update *artifact_path*'s SHA-256 digest in ``manifest.sha256.json``."""
    manifest_path = models_dir / MANIFEST_FILENAME
    data: dict[str, str] = {}
    if manifest_path.is_file():
        try:
            loaded = json.loads(manifest_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = {str(k): str(v) for k, v in loaded.items()}
        except (OSError, ValueError):
            data = {}
    data[artifact_path.name] = sha256_file(artifact_path)
    manifest_path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return data


def verify_artifact(artifact_path: Path) -> None:
    """Verify *artifact_path* against sibling ``manifest.sha256.json`` if present.

    Raises ``ValueError`` on hash mismatch.
    """
    manifest_path = artifact_path.parent / MANIFEST_FILENAME
    if not manifest_path.is_file():
        return
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected = data.get(artifact_path.name)
    if not expected:
        return
    actual = sha256_file(artifact_path)
    if actual != expected:
        raise ValueError(
            f"SHA-256 mismatch for {artifact_path.name}: expected {expected}, got {actual}"
        )
