"""Event-chain tokenization for the Markov sequence anomaly model. Owner: AI-2.

See docs/TEAM_TASKS.md (AI-2) and P1-G.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal

from bank.common.contracts import Event
from simulator.common import to_amman

UNKNOWN_TOKEN = "<UNK>"


@dataclass
class TokenContext:
    known_pairs: set[tuple[str, str]] = field(default_factory=set)
    known_beneficiaries: set[str] = field(default_factory=set)


def hour_bucket(ts: str | datetime) -> str:
    """Bucket UTC timestamp into Asia/Amman time-of-day: work, evening, or night."""
    dt = datetime.fromisoformat(ts) if isinstance(ts, str) else ts
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    hour = to_amman(dt).hour
    if 8 <= hour < 16:
        return "work"
    if 16 <= hour < 22:
        return "evening"
    return "night"


def amount_bucket(amount_jod: str | Decimal) -> str:
    """Bucket JOD amount: S < 1,000; M <= 50,000; L > 50,000."""
    val = Decimal(amount_jod) if not isinstance(amount_jod, Decimal) else amount_jod
    if val < Decimal(1_000):
        return "S"
    if val <= Decimal(50_000):
        return "M"
    return "L"


def tokenize(chain: list[Event], context: TokenContext) -> list[str]:
    """Convert an event chain into a wrapped sequence of symbolic tokens."""
    if not chain:
        return []

    first = chain[0]
    tokens = [f"<START>|{first.service_id}|{first.op_type}"]
    maker_id = first.actor_id

    for event in chain:
        h = hour_bucket(event.ts)
        a = amount_bucket(event.amount_jod)
        tokens.append(f"{event.type}|{event.channel}|h={h}|a={a}")
        if event.type == "CREATED":
            ben_state = "known" if event.beneficiary_id in context.known_beneficiaries else "new"
            tokens.append(f"ben={ben_state}")
        elif event.type == "APPROVED":
            pair_state = "known" if (maker_id, event.actor_id) in context.known_pairs else "new"
            tokens.append(f"pair={pair_state}")

    tokens.append("<END>")
    return tokens
