"""Run all 12 scenario tests and write JUnit XML to results/scenarios.xml.

Owner: SEC-4 (P4-A).
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def main() -> int:
    out_xml = Path("results/scenarios.xml")
    out_xml.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable,
        "-P",
        "-m",
        "pytest",
        "-m",
        "scenario",
        f"--junitxml={out_xml}",
        "-v",
    ]
    proc = subprocess.run(cmd, check=False)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
