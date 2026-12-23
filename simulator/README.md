# `simulator/` — Synthetic Bank Traffic & Attack Generators

## Interface
- `seed_data.py`: Generates deterministic `data/seed/*.json` and loads them into Postgres (`--load-db`).
- `offline_generator.py`: Vectorized PyArrow generator producing `data/sim/day_01..XX.parquet` and `meta.json` (default `--start 2026-11-03` so `day_13` & `day_14` are full business days).
- `normal_day.py`: Live traffic generator for the Compose `sim` profile.
- `attacks/{binance_replay,scenarios}.py` & `attacks/rogue/`: Seeded attack replay, Scenario 6/9 generators, and isolated `rogue` container.

## Invariants
- All random processes take `--seed` (default `42`) with deterministic UUID generation.
- `guard/` does NOT import from `simulator/`.

## Side Effects
- Writes Parquet/JSON files to `data/sim/` and `data/seed/`, or inserts seed rows into Postgres with `--load-db`.

## Verification
- `python -P -m pytest tests/unit/test_seed.py tests/unit/test_generator.py tests/unit/test_scenario_generators.py`
