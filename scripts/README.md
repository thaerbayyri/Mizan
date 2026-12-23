# `scripts/` — Setup, Benchmark, Audit & Demo CLIs

## Interface
- `pin_images.py`: Pins per-service bank container image digests into `guard/trusted_images.lock.json`.
- `verify_audit.py`: Verifies the SHA-256 hash chain in Postgres `audit_log` (supports `--expected-min-id`, `--expected-head`).
- `run_baseline.py` / `run_guarded.py`: Replays identical seeded Binance-style attacks against legacy vs. guarded stacks (`run_guarded.py` executes inside `rogue` when running).
- `run_all_scenarios.py`, `bench.py`, `report.py`, `demo.py`, `clean_run.sh`.

## Invariants
- Never falls back to hardcoded DB passwords; fails fast if `DATABASE_URL` / `POSTGRES_PASSWORD` is missing.
- `demo.py` propagates non-zero exit codes from `verify_audit.py`.

## Side Effects
- Writes JSON/Markdown reports under `results/` (gitignored) and `guard/trusted_images.lock.json`.

## Verification
- `python scripts/demo.py --non-interactive --dry-run`
- `python scripts/report.py && python -P -m pytest tests/unit/test_numbers_consistency.py`
