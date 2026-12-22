"""Ensure numbers in results/ai_eval.md, results/ai_eval.json, and results/metrics.md match.

Owner: AI-3 (P4-E).
"""

from __future__ import annotations

import json
import re
from pathlib import Path


def test_ai_eval_and_metrics_numbers_consistent() -> None:
    results_dir = Path("results")
    ai_json_path = results_dir / "ai_eval.json"
    ai_md_path = results_dir / "ai_eval.md"
    metrics_md_path = results_dir / "metrics.md"

    assert ai_json_path.is_file(), "Missing results/ai_eval.json"
    assert ai_md_path.is_file(), "Missing results/ai_eval.md"
    assert metrics_md_path.is_file(), "Missing results/metrics.md"

    data = json.loads(ai_json_path.read_text(encoding="utf-8"))
    ai_md = ai_md_path.read_text(encoding="utf-8")
    metrics_md = metrics_md_path.read_text(encoding="utf-8")

    hold_str = f"{data['normal_hold_rate_pct']:.2f}%"
    coll_str = f"{data['collusion_detection_pct']:.1f}%"
    p50_str = f"{data['latency_p50_ms']:.2f} ms"
    p95_str = f"{data['latency_p95_ms']:.2f} ms"

    # Cross-check ai_eval.md
    assert hold_str in ai_md
    assert coll_str in ai_md
    assert p50_str in ai_md
    assert p95_str in ai_md

    # Cross-check metrics.md
    assert hold_str in metrics_md
    assert coll_str in metrics_md
    assert p50_str in metrics_md
    assert p95_str in metrics_md

    # Ensure regex finds exact single hold rate in ai_eval.md
    m = re.search(r"Normal HOLD rate.*?\*\*`([0-9.]+%)`\*\*", ai_md)
    assert m is not None and m.group(1) == hold_str
