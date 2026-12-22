"""Build results/metrics.md from baseline.json, guarded.json, scenarios.xml, ai_eval.json, and bench.json.

Owner: SEC-4 (P4-A).
"""

from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

SCENARIO_META: dict[str, tuple[str, str, str]] = {
    "01": (
        "Rogue container (stolen cert)",
        "Provenance / mTLS / Attestor",
        "BLOCK (UNTRUSTED_SOURCE)",
    ),
    "02": ("Unsigned / no approval", "State Machine", "BLOCK (INCOMPLETE_CHAIN)"),
    "03": ("Maker is checker", "State Machine (SoD)", "BLOCK (MAKER_IS_CHECKER)"),
    "04": ("Forged event signature", "Ed25519 signature check", "BLOCK (BAD_EVENT_SIGNATURE)"),
    "05": ("Duplicate sign request", "Idempotency", "BLOCK (DUPLICATE_SIGN_REQUEST)"),
    "06": ("Amount splitting (Smurfing)", "Circuit Breaker + IForest", "HOLD / burst detected"),
    "07": ("Velocity burst", "Dynamic Circuit Breaker", "HOLD_NEW / CHANNEL_FROZEN"),
    "08": ("Sensitive operation", "Sensitive Ops Gate", "HOLD (SENSITIVE_OP)"),
    "09": ("Staff collusion", "Markov + Combined AI", "HOLD (UNUSUAL_SEQUENCE)"),
    "10": ("AI HOLD-only constraint", "Decision orchestration", "HOLD only (never BLOCK alone)"),
    "11": ("Guard outage (Fail-closed)", "Guarded signer gateway", "403 / reject signing"),
    "12": ("Audit log tampering", "Hash chain + verify_audit", "Tampered row detected"),
}


def _load_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _parse_scenarios_xml(xml_path: Path) -> list[dict[str, str]]:
    cases: dict[str, list[str]] = {}
    if xml_path.is_file():
        tree = ET.parse(xml_path)
        root = tree.getroot()
        for tc in root.iter("testcase"):
            classname = tc.attrib.get("classname", "")
            name = tc.attrib.get("name", "")
            num = None
            for key in SCENARIO_META:
                if f"test_{key}_" in classname or f"test_{key}_" in name:
                    num = key
                    break
            if num is None:
                continue
            failed = tc.find("failure") is not None or tc.find("error") is not None
            skipped = tc.find("skipped") is not None
            status = "FAIL" if failed else ("SKIP" if skipped else "PASS")
            cases.setdefault(num, []).append(status)
    else:
        print(f"warning: {xml_path} missing; marking all scenarios PENDING", file=sys.stderr)

    if xml_path.is_file() and not cases:
        print(f"warning: {xml_path} has 0 matching scenario testcases", file=sys.stderr)

    rows: list[dict[str, str]] = []
    for num in sorted(SCENARIO_META):
        title, control, expected = SCENARIO_META[num]
        statuses = cases.get(num, [])
        if not statuses:
            actual = "Not run"
            verdict = "PENDING"
        elif "FAIL" in statuses:
            actual = f"Failed ({statuses.count('FAIL')}/{len(statuses)})"
            verdict = "FAIL"
        elif all(s == "SKIP" for s in statuses):
            actual = "Skipped"
            verdict = "SKIP"
        else:
            actual = f"Passed ({statuses.count('PASS')}/{len(statuses)})"
            verdict = "PASS"
        rows.append(
            {
                "num": num,
                "scenario": title,
                "control": control,
                "expected": expected,
                "actual": actual,
                "status": verdict,
            }
        )
    return rows


def build_report(results_dir: Path = Path("results")) -> str:
    baseline = _load_json(results_dir / "baseline.json")
    guarded = _load_json(results_dir / "guarded.json")
    ai_eval = _load_json(results_dir / "ai_eval.json")
    bench = _load_json(results_dir / "bench.json")
    scenarios = _parse_scenarios_xml(results_dir / "scenarios.xml")

    base_delta = float(baseline.get("loss_jod", 0.0))
    base_total = float(baseline.get("total_loss_jod", 0.0))
    guard_loss = float(guarded.get("loss_jod", 0.0))
    if base_delta > 0:
        loss_pct = f"{(guard_loss / base_delta) * 100.0:.2f}%"
    elif base_total > 0 and guard_loss == 0.0:
        loss_pct = (
            f"0.00% (vs total_loss_jod={base_total:.1f}; delta=0.0 due to unseeded attacker IDs)"
        )
    else:
        loss_pct = "N/A"

    det_s = guarded.get("detection_seconds")
    det_str = f"{det_s:.4f} s" if isinstance(det_s, (int, float)) else "N/A"

    fp_pct = ai_eval.get("normal_hold_rate_pct")
    fp_str = f"{fp_pct:.2f}%" if isinstance(fp_pct, (int, float)) else "N/A"

    coll_pct = ai_eval.get("collusion_detection_pct")
    coll_str = f"{coll_pct:.1f}%" if isinstance(coll_pct, (int, float)) else "N/A"

    smurf_score = ai_eval.get("smurfing_score")
    smurf_flag = ai_eval.get("smurfing_is_anomalous")

    model_p50 = ai_eval.get("latency_p50_ms")
    model_p95 = ai_eval.get("latency_p95_ms")
    model_lat_str = (
        f"`{model_p50:.2f} ms` / `{model_p95:.2f} ms`"
        if isinstance(model_p50, (int, float)) and isinstance(model_p95, (int, float))
        else "N/A"
    )

    p95_bench = bench.get("p95_ms")
    p95_str = f"{p95_bench:.2f} ms" if isinstance(p95_bench, (int, float)) else "N/A"
    rps_str = f"{bench.get('rps', 0):.2f} req/s" if bench else "N/A"

    base_ok = baseline.get("successful", 0)
    base_req = baseline.get("attack_requests", 0)

    lines = [
        "# Verification & Metrics Report — Flow Guard (Mizan)",
        "",
        "## 1. The 12 Scenarios",
        "",
        "| # | Scenario | Security Control | Expected | Actual | Result |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in scenarios:
        lines.append(
            f"| {r['num']} | {r['scenario']} | {r['control']} | {r['expected']} | {r['actual']} | **{r['status']}** |"
        )

    lines.extend(
        [
            "",
            "## 2. Four Core Metrics",
            "",
            "| Metric | Target | Measured | Source |",
            "| --- | --- | --- | --- |",
            f"| Loss ratio vs. legacy baseline | `< 1%` | **{loss_pct}** (baseline: `{base_ok}/{base_req}` accepted; guarded: `{guarded.get('protected_jod', 0):.3f}` JOD protected, `{guard_loss:.3f}` JOD loss) | `results/baseline.json` + `results/guarded.json` |",
            f"| Detection time (first attack → first `BLOCK`/`FREEZE`) | `< 5 s` | **{det_str}** | `results/guarded.json` |",
            f"| False hold rate (`day_14` normal) | `< 0.5%` | **{fp_str}** (collusion detection: **{coll_str}**, model `p50/p95`: {model_lat_str}) | `results/ai_eval.json` |",
            f"| `/authorize` `p95` latency (Locust) | `< 50 ms` | **{p95_str}** (rate: {rps_str}) | `results/bench.json` |",
            "",
            "## 3. Binance Comparison",
            "",
            "- **Binance (manual stop):** `20:05 → ~22:30 UTC` (~2.5 hours).",
            f"- **Flow Guard:** **{det_str}** until the first automated `BLOCK`/`FREEZE`.",
            "",
            "## 4. Transparency Notes & Unmet Targets",
            "",
            "- All transactions and attacks use **synthetic simulated data** (`seed=42`).",
            f"- **Latency miss:** `/authorize` `p95` is **{p95_str}** vs target `< 50 ms` (single-worker Docker Desktop dev stack; Locust hits unapproved `BLOCK` paths).",
            f"- **False hold rate miss:** `day_14` normal HOLD rate is **{fp_str}** vs target `< 0.5%`.",
            f"- **AI model latency miss:** Combined CPU `p95` is **`{model_p95 if model_p95 is not None else 'N/A'} ms`** vs `< 10 ms` budget.",
            f"- **Scenario 6 IForest gap:** `smurfing_score = {smurf_score}` (`is_anomalous={smurf_flag}`); burst detection relies on the circuit breaker.",
            f"- **Baseline delta note:** `results/baseline.json` recorded `{base_ok}/{base_req}` unauthorized accepts (`total_loss_jod = {base_total:.1f}`), while `loss_jod` delta was `{base_delta:.1f}` because attacker beneficiary IDs were not pre-seeded with `is_attacker=true` in live Postgres.",
            "",
        ]
    )
    text = "\n".join(lines)
    out = results_dir / "metrics.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return text


def main() -> int:
    text = build_report(Path("results"))
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
