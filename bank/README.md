# `bank/` — Mock Bank Microservices

## Interface
- `payments_svc.py` (`POST /payments`, `POST /payments/{id}/submit`): Maker service emitting `CREATED` + `VALIDATED` and forwarding approved chains to `guard_nginx:8443/authorize` (guarded) or `signer_gateway` (legacy).
- `approvals_svc.py` (`POST /payments/{id}/approve`): Checker service emitting `APPROVED`.
- `limits_svc.py` (`POST /payments/{id}/check-limits`): Cumulative daily limit & balance check emitting `LIMIT_CHECKED`.
- `payroll_svc.py` (`POST /salary-batches`, `POST /salary-batches/{id}/submit`): `salary_batch` workflow.
- `recorder.py`: Redis Streams (`events:all`) consumer persisting events idempotently to Postgres.
- `signer_gateway.py` (`POST /sign`, `GET /stats`): Isolated on `signer_internal`, verifies `X-Proxy-Secret`, `X-Client-CN: guard`, and Ed25519 `X-Guard-Token` in `guarded` mode.

## Invariants
- Every service builds its own Docker target (`bank/Dockerfile`) for a unique image digest.
- Input, actor, account, and beneficiary validation happens **before** emitting `CREATED`.
- `recorder.py` commits Postgres rows **before** calling `XACK` on Redis Streams.
- `signer_gateway.py` debits `accounts` with `balance_jod >= amount` inside the same transaction as `ledger` insert.

## Side Effects
- Publishes signed Ed25519 events to Redis Streams (`events:{payment_id}` with 7d TTL, and `events:all`).
- Writes to Postgres (`accounts`, `events`, `ledger`) via least-privilege `bank_app` role.

## Verification
- `python -P -m pytest tests/unit/test_emitters.py tests/unit/test_signing.py`
- `python -P -m pytest -m integration tests/integration/test_e2e_payment.py`
