"""Unit tests for infra/certs/gen_certs.sh. Owner: SEC-1."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "infra" / "certs" / "gen_certs.sh"

SERVICES = (
    "payments_svc",
    "approvals_svc",
    "limits_svc",
    "payroll_svc",
    "guard",
    "signer_gateway",
    "guard_nginx",
    "signer_nginx",
    "dashboard",
)


def _find_bash() -> str | None:
    git_bash = Path(r"C:\Program Files\Git\bin\bash.exe")
    if git_bash.exists():
        return str(git_bash)
    return shutil.which("bash")


def _find_openssl(bash_path: str | None) -> str | None:
    found = shutil.which("openssl")
    if found:
        return found
    if bash_path:
        candidate = Path(bash_path).parent.parent / "usr" / "bin" / "openssl.exe"
        if candidate.exists():
            return str(candidate)
    return None


def test_gen_certs_creates_valid_ca_and_service_certs(tmp_path: Path) -> None:
    bash = _find_bash()
    openssl = _find_openssl(bash)
    if not bash or not openssl:
        pytest.skip("bash and openssl are required to test gen_certs.sh")

    certs_dir = tmp_path / "certs"
    env = {**os.environ, "CERTS_DIR": str(certs_dir)}
    res = subprocess.run([bash, str(SCRIPT)], check=False, env=env, capture_output=True, text=True)
    if res.returncode != 0:
        pytest.fail(f"gen_certs.sh failed:\nstdout={res.stdout}\nstderr={res.stderr}")

    ca_crt = certs_dir / "ca.crt"
    assert ca_crt.exists()
    assert (certs_dir / "ca.key").exists()

    for svc in SERVICES:
        crt = certs_dir / f"{svc}.crt"
        key = certs_dir / f"{svc}.key"
        assert crt.exists(), f"missing cert for {svc}"
        assert key.exists(), f"missing key for {svc}"

        verify = subprocess.run(
            [openssl, "verify", "-CAfile", str(ca_crt), str(crt)],
            capture_output=True,
            text=True,
            check=True,
        )
        assert "OK" in verify.stdout

        subject = subprocess.run(
            [openssl, "x509", "-in", str(crt), "-noout", "-subject"],
            capture_output=True,
            text=True,
            check=True,
        )
        assert f"CN = {svc}" in subject.stdout or f"CN={svc}" in subject.stdout

    # Stolen material matches payments_svc for Scenario 1 demo.
    assert (certs_dir / "stolen" / "payments_svc.key").read_bytes() == (
        certs_dir / "payments_svc.key"
    ).read_bytes()
    assert (certs_dir / "stolen" / "payments_svc.crt").read_bytes() == (
        certs_dir / "payments_svc.crt"
    ).read_bytes()

    # Idempotency: running again without --force preserves existing CA cert.
    ca_before = ca_crt.read_bytes()
    subprocess.run([bash, str(SCRIPT)], env=env, capture_output=True, text=True, check=True)
    assert ca_crt.read_bytes() == ca_before
