"""Unit tests for deterministic seed data generator and simulator helpers."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from simulator.common import IBAN_RE, is_business_hours
from simulator.seed_data import write_seed_files


def test_seed_is_deterministic(tmp_path: Path) -> None:
    dir_a = tmp_path / "a"
    dir_b = tmp_path / "b"
    files_a = write_seed_files(dir_a, seed=42)
    files_b = write_seed_files(dir_b, seed=42)

    assert set(files_a.keys()) == set(files_b.keys())
    for name in files_a:
        assert files_a[name].read_bytes() == files_b[name].read_bytes()


def test_seed_counts_ibans_and_ranges(tmp_path: Path) -> None:
    write_seed_files(tmp_path, seed=42)

    accounts = json.loads((tmp_path / "accounts.json").read_text(encoding="utf-8"))
    assert len(accounts) == 2000
    individuals = [a for a in accounts if a["kind"] == "individual"]
    companies = [a for a in accounts if a["kind"] == "company"]
    assert len(individuals) == 1400
    assert len(companies) == 600

    for acc in accounts:
        limit = Decimal(acc["daily_limit_jod"])
        balance = Decimal(acc["balance_jod"])
        if acc["kind"] == "individual":
            assert Decimal(5000) <= limit <= Decimal(20000)
        else:
            assert Decimal(50000) <= limit <= Decimal(2000000)
        assert limit * Decimal(10) <= balance <= limit * Decimal(50)

    beneficiaries = json.loads((tmp_path / "beneficiaries.json").read_text(encoding="utf-8"))
    assert len(beneficiaries) == 5020
    attackers = [b for b in beneficiaries if b["is_attacker"]]
    normals = [b for b in beneficiaries if not b["is_attacker"]]
    assert len(normals) == 5000
    assert len(attackers) == 20
    for ben in beneficiaries:
        assert IBAN_RE.match(ben["iban"]), ben["iban"]


def test_employees_and_maker_checker_pairs(tmp_path: Path) -> None:
    write_seed_files(tmp_path, seed=42)

    employees = json.loads((tmp_path / "employees.json").read_text(encoding="utf-8"))
    pairs = json.loads((tmp_path / "maker_checker_pairs.json").read_text(encoding="utf-8"))

    by_role: dict[str, set[str]] = {}
    for emp in employees:
        by_role.setdefault(emp["role"], set()).add(emp["id"])

    assert len(by_role["maker"]) == 30
    assert len(by_role["checker"]) == 25
    assert len(by_role["reviewer"]) == 5
    assert len(by_role["operator"]) == 2

    assert set(pairs.keys()) == by_role["maker"]
    for maker, checkers in pairs.items():
        assert 2 <= len(checkers) <= 3
        assert len(set(checkers)) == len(checkers)
        assert maker not in checkers
        assert set(checkers).issubset(by_role["checker"])


def test_business_hours_amman() -> None:
    # 2026-11-22 is a Sunday. 05:00 UTC == 08:00 Asia/Amman (UTC+3).
    assert is_business_hours(datetime(2026, 11, 22, 5, 0, tzinfo=UTC)) is True
    assert is_business_hours(datetime(2026, 11, 22, 12, 59, tzinfo=UTC)) is True
    # 13:00 UTC == 16:00 Amman (closed)
    assert is_business_hours(datetime(2026, 11, 22, 13, 0, tzinfo=UTC)) is False
    # 2026-11-20 is a Friday (weekend in Jordan)
    assert is_business_hours(datetime(2026, 11, 20, 7, 0, tzinfo=UTC)) is False
    # 2026-11-21 is a Saturday (weekend in Jordan)
    assert is_business_hours(datetime(2026, 11, 21, 7, 0, tzinfo=UTC)) is False
