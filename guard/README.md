# `guard/` — Independent Policy, Provenance & Decision Service

## Interface
- `api.py`: FastAPI service on `guard_internal:8000` (`POST /authorize`, `GET /health`, `GET /decisions`).
- `api_review.py`: Authenticated operator/reviewer endpoints (`GET/POST /review`, `GET /breaker`, `POST /breaker/reset`).
- `decision.py`: 6-stage fail-closed orchestrator (`provenance` → `state_machine` → `idempotency` → `circuit_breaker` → `sensitive_ops` → `anomaly`).
- `provenance.py` & `attestor.py`: mTLS CN + pinned image digest (`docker-proxy` on `attest_internal`, thread-safe negative cache) + allowed ops/channels.
- `state_machine.py`, `policies.py`, `policies.yaml`, `idempotency.py`, `circuit_breaker.py`, `sensitive_ops.py`, `review.py`, `token.py`, `audit_log.py`, `reasons.py`.

## Invariants
- Fails closed on startup if policy, keys, registry, or mTLS certs are missing (`ENV != test`).
- Every decision is persisted to SHA-256 hash-chained `audit_log` **before** returning or forwarding.
- Anomaly models (`guard/anomaly/`) can only add `HOLD`, never `BLOCK` or `FREEZE` alone.
- `policies.yaml`, `trusted_images.lock.json`, and `registry.json` are mounted `:ro`.

## Side Effects
- Reads live event chains from `redis` (`events:{payment_id}`), stores security state in isolated `guard_redis`, appends to Postgres `audit_log`/`review_queue` via `guard_app`, and forwards `ALLOW` tokens to `signer_nginx:8443/sign`.

## Verification
- `python -P -m pytest tests/unit/test_state_machine.py tests/unit/test_provenance.py tests/unit/test_circuit_breaker.py tests/unit/test_audit_chain.py tests/unit/test_sensitive_ops.py tests/unit/test_decision.py`
