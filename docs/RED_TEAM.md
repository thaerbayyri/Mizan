# Red Team Report — Attempts to Break the Guard (`docs/RED_TEAM.md`)

- **Branch:** `phase4/verification-and-numbers`
- **Automated Test File:** [`tests/redteam/test_redteam.py`](../tests/redteam/test_redteam.py)
- **Run Command:** `pytest tests/redteam -v`

| # | Attempt | Expected | Actual Result | Status | Fix / Owner |
| --- | --- | --- | --- | --- | --- |
| 1 | Call `guard:8000`, `docker-proxy:2375`, and `signer_gateway:8000` directly from inside `rogue` | Unreachable (4-network isolation) | `docker port` empty; all 3 intra-network `curl` probes from `rogue` fail to connect (`guard_internal`, `attest_internal`, `signer_internal` are `internal: true`) | **Attempt failed (safe)** | 4-network split in `docker-compose.yml` (`SEC-4`) |
| 2 | Send `X-Client-CN: payments_svc` through `guard_nginx` with no client cert and with a self-signed CA cert | Rejected by `nginx` (`400`/`403`) | No cert → `HTTP 400`; untrusted CA cert → `HTTP 400` | **Attempt failed (safe)** | — |
| 3 | Replay or tamper `X-Guard-Token` (amount, beneficiary, expiry, missing) with valid `X-Client-CN: guard` | Rejected by signing gateway (`403`) | Missing → `403 MISSING_GUARD_TOKEN`; tampered amount/beneficiary → `403 GUARD_TOKEN_MISMATCH`; expired → `403 INVALID_OR_EXPIRED_GUARD_TOKEN` | **Attempt failed (safe)** | Bound `account_id`, `beneficiary_id`, `op_type` (`SEC-1`/`SEC-4`) |
| 4 | Event signed by `limits_svc` claiming `APPROVED` + signed event with modified `payment_id` | `BLOCK` by state machine | Unauthorized emitter → `BLOCK` (`UNAUTHORIZED_EMITTER`); tampered event → `BLOCK` (`BAD_EVENT_SIGNATURE`, `CHAIN_MISMATCH`) | **Attempt failed (safe)** | — |
| 5 | Smurf `600,000` JOD into `600 × 1,000` JOD with valid approvals (unit) | Circuit breaker escalation (`HOLD_NEW` / `CHANNEL_FROZEN`) | Threshold breach detected and circuit breaker escalated before the wave completed | **Attempt failed (safe)** | — |
| 6 | Send `/sign` directly to the signing gateway without a valid guard token | Immediate `fail-closed` rejection (`403`) | `HTTP 403` with zero database writes (`ledger` untouched) | **Attempt failed (safe)** | — |
| 7 | Attempt to modify `guard/policies.yaml` and `guard/trusted_images.lock.json` inside `guard` | Read-only filesystem | `touch` fails with `Read-only file system` on both files | **Attempt failed (safe)** | Mounted `:ro` in `docker-compose.yml` (`SEC-4`) |

## Summary of Findings

- **7/7 attack attempts failed completely**, prevented by network isolation, mandatory mTLS, Ed25519 and `X-Guard-Token` verification, the state machine, the circuit breaker, and mounting `guard/policies.yaml` as `:ro`.
