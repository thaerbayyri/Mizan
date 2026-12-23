"""Ensure numbers in ai_eval.{json,md}, guarded.json, baseline.json, bench.json, and metrics.md match.

Owner: AI-3 (P4-E).
"""

from __future__ import annotations

import json
import re
from pathlib import Path


def test_ai_eval_and_metrics_numbers_consistent() -> None:
    results_dir = Path("results")
    ai_data = json.loads((results_dir / "ai_eval.json").read_text(encoding="utf-8"))
    ai_md = (results_dir / "ai_eval.md").read_text(encoding="utf-8")
    metrics_md = (results_dir / "metrics.md").read_text(encoding="utf-8")

    hold_str = f"{ai_data['normal_hold_rate_pct']:.2f}%"
    coll_str = f"{ai_data['collusion_detection_pct']:.1f}%"
    p50_str = f"{ai_data['latency_p50_ms']:.2f} ms"
    p95_str = f"{ai_data['latency_p95_ms']:.2f} ms"

    for token in (hold_str, coll_str, p50_str, p95_str):
        assert token in ai_md, f"{token} missing from ai_eval.md"
        assert token in metrics_md, f"{token} missing from metrics.md"

    m = re.search(r"Normal HOLD rate.*?\*\*`([0-9.]+%)`\*\*", ai_md)
    assert m is not None and m.group(1) == hold_str

    guarded_path = results_dir / "guarded.json"
    if guarded_path.is_file():
        guarded = json.loads(guarded_path.read_text(encoding="utf-8"))
        if isinstance(guarded.get("detection_seconds"), (int, float)):
            assert f"{guarded['detection_seconds']:.4f} s" in metrics_md
        prot = float(guarded.get("protected_jod", 0))
        assert (f"{prot:,.3f}" in metrics_md) or (f"{prot:.3f}" in metrics_md)

    bench_path = results_dir / "bench.json"
    if bench_path.is_file():
        bench = json.loads(bench_path.read_text(encoding="utf-8"))
        if isinstance(bench.get("p95_ms"), (int, float)):
            assert f"{bench['p95_ms']:.2f} ms" in metrics_md
        if isinstance(bench.get("rps"), (int, float)):
            assert f"{bench['rps']:.2f} req/s" in metrics_md

    baseline_path = results_dir / "baseline.json"
    if baseline_path.is_file():
        baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
        denom = float(baseline.get("loss_jod", 0.0)) or float(baseline.get("accepted_jod", 0.0))
        assert denom > 0, "baseline.json must record non-zero loss_jod or accepted_jod"
        assert "| Loss ratio vs. legacy baseline | `< 1%` | **N/A**" not in metrics_md


def test_docs_and_reports_match_results() -> None:
    """Guard against stale metrics drifting in reports, GATES.md, and demo docs."""
    results_dir = Path("results")

    obsolete_tokens = ("1.29%", "560.00 ms", "560 ms", "0.259", "4,018,829.189", "CONDITIONAL PASS")
    doc_paths = [
        Path("reporte/phase-4-report.md"),
        Path("reporte/phase-5-report.md"),
        Path("docs/GATES.md"),
        Path("docs/DEMO.md"),
        Path("scripts/record_demo.md"),
    ]
    for path in doc_paths:
        text = path.read_text(encoding="utf-8")
        for stale in obsolete_tokens:
            assert stale not in text, f"Stale metric {stale!r} still present in {path}"

    phase4_text = Path("reporte/phase-4-report.md").read_text(encoding="utf-8")
    demo_text = Path("docs/DEMO.md").read_text(encoding="utf-8")
    gates_text = Path("docs/GATES.md").read_text(encoding="utf-8")

    ai_path = results_dir / "ai_eval.json"
    if ai_path.is_file():
        ai_data = json.loads(ai_path.read_text(encoding="utf-8"))
        hold_str = f"{ai_data['normal_hold_rate_pct']:.2f}%"
        assert hold_str in phase4_text, f"{hold_str!r} missing from reporte/phase-4-report.md"

    bench_path = results_dir / "bench.json"
    if bench_path.is_file():
        bench = json.loads(bench_path.read_text(encoding="utf-8"))
        p95_str = f"{bench['p95_ms']:.2f} ms"
        assert p95_str in phase4_text, f"{p95_str!r} missing from reporte/phase-4-report.md"
        assert f"{bench['p95_ms']:.1f} ms" in gates_text or p95_str in gates_text

    guarded_path = results_dir / "guarded.json"
    if guarded_path.is_file():
        guarded = json.loads(guarded_path.read_text(encoding="utf-8"))
        prot_str = f"{float(guarded['protected_jod']):,.3f}"
        assert prot_str in phase4_text, f"{prot_str!r} missing from reporte/phase-4-report.md"
        assert prot_str in demo_text, f"{prot_str!r} missing from docs/DEMO.md"
        assert prot_str in gates_text
        assert float(guarded["detection_seconds"]) < 5.0
