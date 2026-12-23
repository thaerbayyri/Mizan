"""Interactive 3-minute live demo runner for Flow Guard (Mizan).

Owner: SEC-4 (P5-A).
Supports ``--non-interactive`` / ``--dry-run`` for automated verification.
Press Ctrl-C at any time to stop cleanly.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def build_demo_steps(
    dashboard_url: str = "http://localhost:8501",
    attacker_url: str = "http://localhost:8502",
) -> list[dict[str, str]]:
    """Return the 4 ordered steps for the 3-minute Flow Guard live demo."""
    return [
        {
            "id": "1",
            "title": "Step 1 · Normal State & Open Dual Dashboards",
            "script": (
                "Welcome. This is the Flow Guard (Mizan) prototype. "
                f"Before you are the Bank Managers Center at {dashboard_url} and "
                f"the Attacker Console at {attacker_url}, running completely locally "
                "with no internet dependency."
            ),
            "action": f"open:{dashboard_url},{attacker_url}",
        },
        {
            "id": "2",
            "title": "Step 2 · Attack in Legacy (Unguarded) Mode",
            "script": (
                "Now we run the same Binance-style attack pattern: unauthorized signing requests "
                "without an approval chain targeting the signing gateway directly in Legacy mode."
            ),
            "action": "baseline",
        },
        {
            "id": "3",
            "title": "Step 3 · Same Attack with Flow Guard Enabled (Guarded)",
            "script": (
                "Now we replay the exact same attack through Flow Guard (mTLS + container image "
                "attestation + state machine + circuit breaker + HOLD-only AI). Notice the immediate "
                "block on the very first request for 'Untrusted source' with zero loss."
            ),
            "action": "guarded",
        },
        {
            "id": "4",
            "title": "Step 4 · Verify Audit Log & Review Results",
            "script": (
                "Finally, we verify the integrity of the hash-chained audit log and review the "
                "12-scenario table, headline metrics, and disclosed targets from the live run."
            ),
            "action": "report",
        },
    ]


def _run_action(action: str, *, duration: float, rate: float, seed: int, dry_run: bool) -> float:
    t0 = time.monotonic()
    if dry_run:
        print(f"  [dry-run] would run action: {action}")
        return time.monotonic() - t0

    if action.startswith("open:"):
        urls = [u.strip() for u in action.removeprefix("open:").split(",") if u.strip()]
        for url in urls:
            print(f"  -> Opening dashboard: {url}")
            try:
                webbrowser.open(url)
            except OSError:
                print(f"  (Open manually in browser: {url})")
    elif action == "baseline":
        mode = os.getenv("SIGNER_MODE", "guarded").lower()
        if mode != "legacy":
            print(
                f"  [NOTE] SIGNER_MODE={mode!r}; legacy baseline requires SIGNER_MODE=legacy "
                "(e.g. docker compose -f docker-compose.yml -f docker-compose.legacy.yml up -d)."
            )
            return time.monotonic() - t0
        cmd = [
            sys.executable,
            "scripts/run_baseline.py",
            "--duration",
            str(duration),
            "--rate",
            str(rate),
            "--seed",
            str(seed),
        ]
        subprocess.run(cmd, check=True)
    elif action == "guarded":
        cmd = [
            sys.executable,
            "scripts/run_guarded.py",
            "--duration",
            str(duration),
            "--rate",
            str(rate),
            "--seed",
            str(seed),
        ]
        subprocess.run(cmd, check=False)
    elif action == "report":
        verify_script = Path("scripts/verify_audit.py")
        if verify_script.is_file():
            print("  -> Running audit hash-chain verification...")
            res = subprocess.run([sys.executable, str(verify_script)], check=False)
            if res.returncode != 0:
                raise RuntimeError("verify_audit.py failed: audit log integrity check did not pass")
        metrics_path = Path("results/metrics.md")
        guarded_path = Path("results/guarded.json")
        if guarded_path.is_file():
            data = json.loads(guarded_path.read_text(encoding="utf-8"))
            print(
                f"  -> guarded: loss={data.get('loss_jod')} JOD | "
                f"protected={data.get('protected_jod')} JOD | "
                f"detection={data.get('detection_seconds')} s"
            )
        if metrics_path.is_file():
            print("\n" + metrics_path.read_text(encoding="utf-8")[:1500])
        else:
            subprocess.run([sys.executable, "scripts/report.py"], check=False)
    return time.monotonic() - t0


def run_demo(
    *,
    duration: float = 5.0,
    rate: float = 10.0,
    seed: int = 42,
    dashboard_url: str = "http://localhost:8501",
    attacker_url: str = "http://localhost:8502",
    interactive: bool = True,
    dry_run: bool = False,
) -> list[dict[str, float | str]]:
    steps = build_demo_steps(dashboard_url=dashboard_url, attacker_url=attacker_url)
    timings: list[dict[str, float | str]] = []
    print("=== Starting Live Demo: Flow Guard (Mizan) ===")
    try:
        for step in steps:
            print("\n" + "-" * 72)
            print(step["title"])
            print(f'Script:\n  "{step["script"]}"')
            if interactive and not dry_run:
                input("\nPress Enter to run this step (or Ctrl-C to stop)... ")
            elapsed = _run_action(
                step["action"],
                duration=duration,
                rate=rate,
                seed=seed,
                dry_run=dry_run,
            )
            print(f"  [DONE] step {step['id']} finished in {elapsed:.2f}s")
            timings.append({"step": step["id"], "elapsed_s": round(elapsed, 2)})
    except KeyboardInterrupt:
        print("\n[STOPPED] Demo stopped cleanly via Ctrl-C.")
    return timings


def main() -> int:
    parser = argparse.ArgumentParser(description="Interactive 3-minute Flow Guard live demo")
    parser.add_argument("--duration", type=float, default=5.0)
    parser.add_argument("--rate", type=float, default=10.0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--dashboard-url", default="http://localhost:8501")
    parser.add_argument("--attacker-url", default="http://localhost:8502")
    parser.add_argument("--non-interactive", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    timings = run_demo(
        duration=args.duration,
        rate=args.rate,
        seed=args.seed,
        dashboard_url=args.dashboard_url,
        attacker_url=args.attacker_url,
        interactive=not args.non_interactive,
        dry_run=args.dry_run,
    )
    total = sum(float(t["elapsed_s"]) for t in timings)
    print(f"\n=== Live Demo Complete ({len(timings)} steps · Total time: {total:.2f}s) ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
