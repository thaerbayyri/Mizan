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
        assert f"{guarded.get('protected_jod', 0):.3f}" in metrics_md

    bench_path = results_dir / "bench.json"
    if bench_path.is_file():
        bench = json.loads(bench_path.read_text(encoding="utf-8"))
        if isinstance(bench.get("p95_ms"), (int, float)):
            assert f"{bench['p95_ms']:.2f} ms" in metrics_md
        if isinstance(bench.get("rps"), (int, float)):
            assert f"{bench['rps']:.2f} req/s" in metrics_md
