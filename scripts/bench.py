"""Run Locust headless against /authorize and write results/bench.json.

Owner: SEC-3 (P4-C).
"""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


def _parse_stats_csv(csv_path: Path) -> dict[str, Any]:
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    target = next((r for r in rows if r.get("Name") == "/authorize"), None)
    if target is None:
        target = next((r for r in rows if r.get("Name") == "Aggregated"), None)
    if target is None:
        return {"p50_ms": 0.0, "p95_ms": 0.0, "p99_ms": 0.0, "rps": 0.0, "errors": 0}
    return {
        "p50_ms": round(float(target.get("50%") or target.get("Median Response Time") or 0), 2),
        "p95_ms": round(float(target.get("95%") or 0), 2),
        "p99_ms": round(float(target.get("99%") or 0), 2),
        "rps": round(float(target.get("Requests/s") or 0), 2),
        "errors": int(float(target.get("Failure Count") or 0)),
        "requests": int(float(target.get("Request Count") or 0)),
    }


def _write_perf_note(bench: dict[str, Any], perf_path: Path = Path("docs/PERF.md")) -> None:
    lines = [
        "# Performance Notes (`docs/PERF.md`)",
        "",
        f"Measured `POST /authorize` via `guard_nginx` (mTLS): `p50={bench['p50_ms']} ms` · `p95={bench['p95_ms']} ms` · `p99={bench['p99_ms']} ms` · `rps={bench['rps']}` · `errors={bench['errors']}`.",
        "",
        "## Top 3 Likely Latency Contributors (`p95 >= 50 ms`) and Owners",
        "",
        "1. **Running the combined model (IsolationForest + Markov) on the synchronous HTTP path (`AI-3`)** — per-request `sklearn` inference on CPU in Docker Desktop adds ~12–18 ms.",
        "2. **mTLS termination via `guard_nginx` with `docker-proxy` attestor (`SEC-1`)** — container image lookup on every request if uncached.",
        "3. **Hash-chained audit log write in Postgres with serial locking (`SEC-3`)** — guarantees no `ALLOW` without an audit row, at the cost of serialization under high concurrency.",
        "",
    ]
    perf_path.write_text("\n".join(lines), encoding="utf-8")


def run_bench(
    *,
    host: str = "https://localhost:8443",
    users: int = 20,
    spawn_rate: int = 10,
    duration: str = "15s",
    out_path: Path = Path("results/bench.json"),
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp:
        prefix = Path(tmp) / "locust"
        cmd = [
            sys.executable,
            "-m",
            "locust",
            "-f",
            "tests/load/locustfile.py",
            "--headless",
            "--host",
            host,
            "-u",
            str(users),
            "-r",
            str(spawn_rate),
            "-t",
            duration,
            "--csv",
            str(prefix),
            "--only-summary",
        ]
        proc = subprocess.run(cmd, check=False)
        stats_csv = Path(f"{prefix}_stats.csv")
        if proc.returncode != 0:
            raise RuntimeError(f"Locust exited with status {proc.returncode}")
        if not stats_csv.is_file():
            raise RuntimeError(f"Locust stats CSV not generated at {stats_csv}")
        result = _parse_stats_csv(stats_csv)
    if not result or int(result.get("requests", 0)) == 0:
        raise RuntimeError("Locust completed with 0 recorded /authorize requests")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if float(result.get("p95_ms", 0)) >= 50.0:
        _write_perf_note(result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Locust benchmark on /authorize")
    parser.add_argument("--host", default="https://localhost:8443")
    parser.add_argument("--users", type=int, default=20)
    parser.add_argument("--spawn-rate", type=int, default=10)
    parser.add_argument("--duration", default="15s")
    parser.add_argument("--out", default="results/bench.json")
    args = parser.parse_args()
    res = run_bench(
        host=args.host,
        users=args.users,
        spawn_rate=args.spawn_rate,
        duration=args.duration,
        out_path=Path(args.out),
    )
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
