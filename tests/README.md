# `tests/` — Unit, Scenario, Integration, Red-Team & Load Tests

## Interface
- `unit/`: Pure, Docker-free unit tests covering contracts, signing, certs, state machine, provenance, circuit breaker, audit chain, sensitive ops, AI models, dashboards, demo, and numbers consistency.
- `scenarios/`: 12 security & AI scenarios (`test_01`..`test_12`).
- `integration/`: Live Docker Compose end-to-end tests (`@pytest.mark.integration`).
- `redteam/test_redteam.py`: 7 automated red-team bypass probes (intra-network isolation from `rogue`, mTLS, token tampering, emitter forgery, smurfing, fail-closed signer, read-only policy).
- `load/locustfile.py`: Headless Locust mTLS benchmark for `POST /authorize`.

## Invariants
- Non-integration tests (`pytest -m "not integration"`) run with zero Docker dependency.
- `test_12_audit_tamper.py` uses an isolated temporary schema and never truncates the shared `audit_log`.

## Side Effects
- Integration tests read/write the local Docker Compose Postgres/Redis stack.

## Verification
- `python -P -m pytest -m "not integration" -v`
- `python -P -m pytest tests/redteam -v`
