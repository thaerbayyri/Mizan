# Phase 5 Report: Live Demo & Backup Video Prep

- **Project:** Flow Guard (Mizan)
- **Date:** 2026-12-23
- **Branch:** `fix/egm-review-phase4-dashboards` (aligned with Gate G4 **`PASS`**)
- **Status:** `PASS` (demo runner, docs, dual-dashboard checklist, tests, and local backup video `docs/demo.mp4` ready)

---

## 1. Summary

| Task | Role | Status | Deliverables |
| --- | --- | --- | --- |
| `P5-A` | `SEC-4` | `PASS` | [`scripts/demo.py`](../scripts/demo.py), [`docs/DEMO.md`](../docs/DEMO.md), [`Makefile`](../Makefile) (`demo` target), [`tests/unit/test_demo.py`](../tests/unit/test_demo.py) |
| `P5-B` | `AI-1` | `PASS` | [`scripts/record_demo.md`](../scripts/record_demo.md) and local backup recording `docs/demo.mp4` (gitignored via `.gitignore`) |

### Key Updates

- **`scripts/demo.py`:** Step 1 opens/references both English LTR dashboards (`http://localhost:8501` Bank Managers Center + `http://localhost:8502` Attacker Console), supports `--dashboard-url` and `--attacker-url`, and Step 4 invokes `scripts/verify_audit.py` before printing `results/guarded.json` and `results/metrics.md`.
- **`docs/DEMO.md`:** Aligned with final verified metrics (`0.57 s` detection, `3,530,494.679 JOD` protected, `0.00%` loss ratio vs `3,031,756.186 JOD` legacy baseline, `0.25%` normal HOLD rate, `37.00 ms` `/authorize` `p95` latency, `0.9998` Scenario 6 smurfing score).
- **`scripts/record_demo.md`:** Updated 3-pane layout (`:8501` 45%, `:8502` 30%, terminal 25%) and aligned guarded detection timing (`0.57 s`).
- **`tests/unit/test_demo.py`:** Verified step order, dual-dashboard URLs, and custom URL CLI flags (`3/3` passing).

---

## 2. Verification Results

| Check | Result | Details |
| --- | --- | --- |
| `.venv\Scripts\python.exe -P -m pytest tests/unit/test_demo.py -v` | `PASS` | `3/3` passed |
| `.venv\Scripts\python.exe scripts/demo.py --non-interactive --dry-run` (×2) | `PASS` | All 4 steps verified cleanly |
| `git check-ignore -v docs/demo.mp4` | `PASS` | Ignored by `.gitignore` (`*.mp4`) so raw video binaries are never committed |
| `.venv\Scripts\python.exe -m ruff check . && .venv\Scripts\python.exe -m ruff format --check .` | `PASS` | Clean |

---

## 3. Final Human Steps Before Presentation

1. Rehearse `python scripts/demo.py` (or `make demo`) end-to-end against the live Docker Compose stack (`http://localhost:8501` + `http://localhost:8502`).
2. Keep `docs/demo.mp4` available locally (or linked via external storage) as the instant fallback if any live container stalls during judging.
