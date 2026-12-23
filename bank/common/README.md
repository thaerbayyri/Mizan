# `bank/common/` — Shared Bank Utilities & Frozen Contracts

## Interface
- `contracts.py`: Pydantic v2 mirrors of `docs/CONTRACTS.md` (`Event`, `AuthorizeRequest`, `AuthorizeResponse`, `AnomalyResult`).
- `canonical.py`: Deterministic `canonical_json()` (`sort_keys=True`, `separators=(",",":")`, `ensure_ascii=False`, `allow_nan=False`, 3-dp `Decimal`).
- `signing.py`: Ed25519 key loading, `sign_event`/`verify_event`, `sign_token`/`verify_token` (finite `exp`, 9 required fields).
- `config.py`, `db.py`, `bus.py`, `clock.py`, `service_base.py`: Env config (no hardcoded password fallback), bounded `ConnectionPool` / `db_conn`, Redis Streams helpers with timeouts/TTLs, and FastAPI service factory.

## Invariants
- Monetary values are always 3-decimal strings or `Decimal`, never `float`.
- `create_mtls_client()` fails closed in `guarded` mode when certificates are missing.

## Side Effects
- None at import time; `bus.publish()` writes to Redis Streams; `db_conn()` opens Postgres connections.

## Verification
- `python -P -m pytest tests/unit/test_contracts.py tests/unit/test_signing.py`
