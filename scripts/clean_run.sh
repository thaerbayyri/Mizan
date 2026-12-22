#!/usr/bin/env bash
set -euo pipefail

# Clean reproducible end-to-end verification run. Owner: AI-2 (P4-G).
START_TOTAL=$(date +%s)

run_step() {
  local name="$1"
  shift
  local t0
  t0=$(date +%s)
  echo "==> [STEP] $name"
  if ! "$@"; then
    echo "!!! [FAIL] $name failed after $(( $(date +%s) - t0 ))s" >&2
    exit 1
  fi
  echo "<== [PASS] $name ($(( $(date +%s) - t0 ))s)"
}

PY="${PYTHON:-.venv/Scripts/python.exe}"
if [ ! -x "$PY" ]; then
  PY="python3"
fi

run_step "train-eval" "$PY" -m guard.anomaly.evaluate
run_step "unit-tests" "$PY" -P -m pytest -m "not integration" --ignore=tests/unit/test_certs.py
run_step "scenarios" "$PY" scripts/run_all_scenarios.py
if curl -kfsS https://localhost:8443/health >/dev/null 2>&1; then
  run_step "redteam-live" "$PY" -P -m pytest tests/redteam -v
else
  echo "==> [SKIP] redteam-live (live stack not reachable at https://localhost:8443)"
  run_step "redteam-unit" "$PY" -P -m pytest tests/redteam -m "not integration" -v
fi
run_step "guarded-attack" "$PY" scripts/run_guarded.py --duration 5 --rate 10 --seed 42
run_step "report" "$PY" scripts/report.py
run_step "numbers-consistency" "$PY" -P -m pytest tests/unit/test_numbers_consistency.py
run_step "lint" "$PY" -m ruff check .

echo "=== ALL STEPS PASSED in $(( $(date +%s) - START_TOTAL ))s ==="
