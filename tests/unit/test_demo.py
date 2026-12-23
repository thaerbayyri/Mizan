"""Unit tests for the interactive Phase 5 demo runner."""

from __future__ import annotations

from scripts.demo import build_demo_steps, run_demo


def test_demo_steps_order_and_script() -> None:
    steps = build_demo_steps()
    assert len(steps) == 4
    assert [s["action"] for s in steps] == [
        "open:http://localhost:8501,http://localhost:8502",
        "baseline",
        "guarded",
        "report",
    ]
    for step in steps:
        assert step["title"]
        assert step["script"]
    assert "http://localhost:8501" in steps[0]["script"]
    assert "http://localhost:8502" in steps[0]["script"]


def test_demo_dry_run_is_fast_and_complete() -> None:
    timings = run_demo(interactive=False, dry_run=True)
    assert len(timings) == 4
    assert all(float(t["elapsed_s"]) < 1.0 for t in timings)


def test_demo_custom_dashboard_urls() -> None:
    steps = build_demo_steps(
        dashboard_url="http://127.0.0.1:9001",
        attacker_url="http://127.0.0.1:9002",
    )
    assert steps[0]["action"] == "open:http://127.0.0.1:9001,http://127.0.0.1:9002"
