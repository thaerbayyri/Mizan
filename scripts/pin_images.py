"""Pin Docker image IDs for approved bank services into guard/trusted_images.lock.json.

Owner: SEC-1 (P2-C). Never includes the ``rogue`` attacker image.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

BANK_SERVICES: tuple[str, ...] = (
    "payments_svc",
    "payroll_svc",
    "approvals_svc",
    "limits_svc",
)
DEFAULT_LOCK_PATH = Path("guard/trusted_images.lock.json")


def _docker_image_id(service: str) -> str | None:
    """Inspect the running container or built image ID for a compose *service*."""
    proc = subprocess.run(
        ["docker", "compose", "ps", "-q", service],
        capture_output=True,
        text=True,
        check=False,
    )
    container_id = proc.stdout.strip()
    if container_id:
        insp = subprocess.run(
            ["docker", "inspect", "--format", "{{.Image}}", container_id],
            capture_output=True,
            text=True,
            check=False,
        )
        image_id = insp.stdout.strip()
        if image_id:
            return image_id

    # Fallback to the service's own built image tag if container is not yet running.
    insp = subprocess.run(
        ["docker", "image", "inspect", "--format", "{{.Id}}", f"flowguard/{service}:dev"],
        capture_output=True,
        text=True,
        check=False,
    )
    image_id = insp.stdout.strip()
    return image_id or None


def build_lock() -> dict[str, list[str]]:
    lock: dict[str, list[str]] = {}
    for service in BANK_SERVICES:
        image_id = _docker_image_id(service)
        if image_id is not None:
            lock[service] = [image_id]
    return lock


def print_diff(old: dict[str, list[str]], new: dict[str, list[str]]) -> None:
    for svc in sorted(set(old) | set(new)):
        prev = old.get(svc, [])
        curr = new.get(svc, [])
        if prev != curr:
            print(f"  {svc}: {prev} -> {curr}")
        else:
            print(f"  {svc}: unchanged ({curr})")


def main(lock_path: Path = DEFAULT_LOCK_PATH) -> int:
    old: dict[str, list[str]] = {}
    if lock_path.is_file():
        old = json.loads(lock_path.read_text(encoding="utf-8"))

    new = build_lock()
    if not new:
        print("ERROR: no bank service image IDs could be resolved from Docker", file=sys.stderr)
        return 1

    print(f"Pinning images to {lock_path}:")
    print_diff(old, new)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.write_text(json.dumps(new, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
