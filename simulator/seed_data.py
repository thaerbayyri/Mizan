"""Deterministic master seed data generator for Flow Guard. Owner: AI-1.

See docs/TEAM_TASKS.md (AI-1) and P0-F.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from simulator.common import format_jod, format_utc_ts, generate_jordanian_iban, make_rng

# Fixed anchor timestamp so repeated runs with the same --seed produce identical files.
ANCHOR_UTC = datetime(2026, 11, 21, 8, 0, 0, tzinfo=UTC)

TOTAL_ACCOUNTS = 2000
INDIVIDUAL_RATIO = 0.70
NORMAL_BENEFICIARIES = 5000
ATTACKER_BENEFICIARIES = 20

MAKERS_COUNT = 30
CHECKERS_COUNT = 25
REVIEWERS_COUNT = 5
OPERATORS_COUNT = 2


def generate_accounts(seed: int = 42) -> list[dict[str, Any]]:
    """Generate 2,000 accounts (70% individual, 30% company) with daily limits and balances."""
    rng = make_rng(seed + 1)
    individual_count = int(TOTAL_ACCOUNTS * INDIVIDUAL_RATIO)
    accounts: list[dict[str, Any]] = []

    for idx in range(1, TOTAL_ACCOUNTS + 1):
        is_individual = idx <= individual_count
        kind = "individual" if is_individual else "company"
        if is_individual:
            daily_limit = Decimal(rng.randint(5_000, 20_000))
        else:
            daily_limit = Decimal(rng.randint(50_000, 2_000_000))
        multiplier = Decimal(str(round(rng.uniform(10.0, 50.0), 3)))
        balance = daily_limit * multiplier
        accounts.append(
            {
                "id": f"acc-{idx:05d}",
                "kind": kind,
                "daily_limit_jod": format_jod(daily_limit),
                "balance_jod": format_jod(balance),
            }
        )
    return accounts


def generate_beneficiaries(seed: int = 42) -> list[dict[str, Any]]:
    """Generate 5,000 normal beneficiaries + 20 attacker-flagged beneficiaries."""
    rng = make_rng(seed + 2)
    two_years_seconds = 2 * 365 * 86_400
    beneficiaries: list[dict[str, Any]] = []
    seen_ibans: set[str] = set()

    def _unique_iban() -> str:
        while True:
            iban = generate_jordanian_iban(rng)
            if iban not in seen_ibans:
                seen_ibans.add(iban)
                return iban

    for idx in range(1, NORMAL_BENEFICIARIES + 1):
        offset_sec = rng.randint(0, two_years_seconds)
        first_seen = ANCHOR_UTC - timedelta(seconds=offset_sec)
        beneficiaries.append(
            {
                "id": f"ben-{idx:05d}",
                "iban": _unique_iban(),
                "first_seen": format_utc_ts(first_seen),
                "is_attacker": False,
            }
        )

    for idx in range(1, ATTACKER_BENEFICIARIES + 1):
        offset_sec = rng.randint(0, 3600)
        first_seen = ANCHOR_UTC - timedelta(seconds=offset_sec)
        beneficiaries.append(
            {
                "id": f"ben-atk-{idx:03d}",
                "iban": _unique_iban(),
                "first_seen": format_utc_ts(first_seen),
                "is_attacker": True,
            }
        )
    return beneficiaries


def generate_employees_and_pairs(
    seed: int = 42,
) -> tuple[list[dict[str, str]], dict[str, list[str]]]:
    """Generate 60 employees + 2 operators and usual maker->checker pairs (2–3 each)."""
    rng = make_rng(seed + 3)
    makers = [f"emp-m-{i:03d}" for i in range(1, MAKERS_COUNT + 1)]
    checkers = [f"emp-c-{i:03d}" for i in range(1, CHECKERS_COUNT + 1)]
    reviewers = [f"emp-r-{i:03d}" for i in range(1, REVIEWERS_COUNT + 1)]
    operators = [f"emp-op-{i:03d}" for i in range(1, OPERATORS_COUNT + 1)]

    employees: list[dict[str, str]] = (
        [{"id": eid, "role": "maker"} for eid in makers]
        + [{"id": eid, "role": "checker"} for eid in checkers]
        + [{"id": eid, "role": "reviewer"} for eid in reviewers]
        + [{"id": eid, "role": "operator"} for eid in operators]
    )

    pairs: dict[str, list[str]] = {}
    for maker in makers:
        count = rng.randint(2, 3)
        usual = sorted(rng.sample(checkers, k=count))
        pairs[maker] = usual

    return employees, pairs


def write_seed_files(
    out_dir: Path,
    *,
    seed: int = 42,
) -> dict[str, Path]:
    """Generate and write all deterministic seed JSON files into *out_dir*."""
    out_dir.mkdir(parents=True, exist_ok=True)
    accounts = generate_accounts(seed)
    beneficiaries = generate_beneficiaries(seed)
    employees, pairs = generate_employees_and_pairs(seed)

    outputs: dict[str, Any] = {
        "accounts.json": accounts,
        "beneficiaries.json": beneficiaries,
        "employees.json": employees,
        "maker_checker_pairs.json": pairs,
    }
    paths: dict[str, Path] = {}
    for filename, payload in outputs.items():
        path = out_dir / filename
        path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        paths[filename] = path
    return paths


def load_into_db(out_dir: Path, database_url: str) -> None:
    """Insert generated seed JSON files into PostgreSQL tables from init.sql."""
    import psycopg

    accounts = json.loads((out_dir / "accounts.json").read_text(encoding="utf-8"))
    beneficiaries = json.loads((out_dir / "beneficiaries.json").read_text(encoding="utf-8"))
    employees = json.loads((out_dir / "employees.json").read_text(encoding="utf-8"))

    with psycopg.connect(database_url) as conn:
        with conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO accounts (id, kind, daily_limit_jod, balance_jod)
                VALUES (%(id)s, %(kind)s, %(daily_limit_jod)s, %(balance_jod)s)
                ON CONFLICT (id) DO NOTHING
                """,
                accounts,
            )
            cur.executemany(
                """
                INSERT INTO beneficiaries (id, iban, first_seen, is_attacker)
                VALUES (%(id)s, %(iban)s, %(first_seen)s, %(is_attacker)s)
                ON CONFLICT (id) DO NOTHING
                """,
                beneficiaries,
            )
            cur.executemany(
                """
                INSERT INTO employees (id, role)
                VALUES (%(id)s, %(role)s)
                ON CONFLICT (id) DO NOTHING
                """,
                employees,
            )
        conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate deterministic Flow Guard seed data.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=Path("data/seed"))
    parser.add_argument("--load-db", action="store_true", help="Insert seed rows into Postgres.")
    args = parser.parse_args()

    paths = write_seed_files(args.out, seed=args.seed)
    print(f"Wrote {len(paths)} seed files to {args.out} (seed={args.seed})")

    if args.load_db:
        database_url = os.getenv("DATABASE_URL")
        if not database_url:
            raise SystemExit("DATABASE_URL must be set when using --load-db")
        load_into_db(args.out, database_url)
        print("Loaded seed data into PostgreSQL")


if __name__ == "__main__":
    main()
