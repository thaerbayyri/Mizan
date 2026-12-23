# Decisions

Record any deviation from docs/SPEC.md here (date, decision, reason).

## 2026-11-21 · Docker stack with placeholder apps (SEC-4)

- Every app container runs `infra/docker/placeholder.py` (GET `/health`) until its owner ships the real app, so `make up` starts the full topology healthy from day one. Owners swap their entry's `command:` in `docker-compose.yml`.
- Three images: `bank` (all bank services, signer, simulator), `guard` (adds numpy/pandas/scikit-learn), `dashboard` (adds Streamlit). Deps per image live in `infra/docker/requirements-*.txt` instead of installing the whole `pyproject.toml`, to keep images small.
- `rogue` uses a different base (`python:3.11-alpine`) so its image id can never match the pinned allowlist.
- nginx fronts are plain HTTP on 8443 for now; SEC-1 adds mTLS in P2-C. Healthchecks use `127.0.0.1` because Alpine resolves `localhost` to IPv6 first.
- Pre-created entries for teammates (owner in each comment): signer_gateway, signer_nginx, guard_nginx, docker-proxy (SEC-1), payroll_svc (SEC-2), dashboard and simulator (AI-1).
- Image dependencies are pinned in `infra/docker/requirements-*.txt`: an unpinned no-cache build backtracked to an old pandas source release and failed. Bump pins deliberately, then rebuild with `--no-cache`.

## 2026-12-23 · Core Architecture & Security Decisions (`P4-F`)

### 1. Attestor-based image check instead of self-reported digest (`SEC-1`)
- **Context:** A compromised container can lie about its own image hash in an HTTP header.
- **Decision:** `guard/attestor.py` queries `docker-socket-proxy` (`CONTAINERS=1`, read-only) and matches the caller's running image ID against `guard/trusted_images.lock.json`.
- **Alternatives:** Self-reported header digest (spoofable); full Docker socket mount on `guard` (excess privilege).
- **Consequences:** Stolen client certs from an unpinned image (`rogue`) are blocked with `UNTRUSTED_SOURCE`. Requires `docker-proxy` on `guard_internal`.

### 2. nginx mTLS termination (`SEC-1`)
- **Context:** Need strict mutual TLS in front of both `guard` and `signer_gateway` without duplicating TLS setup in every Python app.
- **Decision:** Terminate mTLS at `guard_nginx` and `signer_nginx`, forwarding verified `X-Client-CN` over `guard_internal`.
- **Alternatives:** Per-service TLS in `uvicorn` (harder to manage cert rotation uniformly).
- **Consequences:** Missing or rogue-CA certificates are rejected with `HTTP 400` before reaching Python code.

### 3. Redis Streams instead of Kafka (`SEC-4`)
- **Context:** Hackathon prototype must run locally on one laptop with minimal RAM and zero external dependencies.
- **Decision:** Use Redis 7 Streams for event transport and Redis ZSETs for sliding-window circuit breakers.
- **Alternatives:** Apache Kafka (heavy JVM footprint, slower cold start).
- **Consequences:** Fast local startup and simple `fakeredis` unit tests; lower durability than multi-broker Kafka (noted in limitations).

### 4. Anomaly models are HOLD-only (`AI-3`)
- **Context:** Unsupervised/statistical models can produce false positives on legitimate bursts (e.g., month-end payroll).
- **Decision:** Combined Markov + IsolationForest outputs can only append `UNUSUAL_SEQUENCE` (→ `HOLD` for human review), never `BLOCK` or `FREEZE` alone.
- **Alternatives:** Auto-blocking on anomaly score (unacceptable operational risk for bank payments).
- **Consequences:** Zero unauthorized ML-only blocks; human reviewers retain final control over edge cases.

### 5. Canonical JSON + Ed25519 signing (`SEC-2`)
- **Context:** Signatures must remain identical across Python services, Postgres storage, and verification.
- **Decision:** Sign `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)` using per-service Ed25519 keys.
- **Alternatives:** Unsorted JSON or shared HMAC secret (breaks non-repudiation across services).
- **Consequences:** Any tampered field (e.g., altered `payment_id` or amount) immediately fails with `BAD_EVENT_SIGNATURE`.

### 6. Per-payment event history & hash-chained audit log (`SEC-2` / `SEC-3`)
- **Context:** Both state-machine verification and tamper-evident post-incident forensics require deterministic ordering.
- **Decision:** Index events by `payment_id` ordered by `ts`, and persist every guard decision in a SHA-256 hash-chained `audit_log` before returning.
- **Alternatives:** Best-effort async audit logging (risks issuing `ALLOW` without a trace during crashes).
- **Consequences:** Tampering with any row is detected immediately by `scripts/verify_audit.py`.

## 2026-12-23 · Audit Remediation Decisions (`SEC-4`)

### 7. Standardize on English LTR everywhere (`B-13`)
- **Context:** Uncommitted doc translations, `guard/anomaly/` factors, and both Streamlit dashboards migrated to English LTR.
- **Decision:** Formally standardize on **English LTR** across docs, anomaly `top_factors`, and both dashboards (retaining bilingual `reasons_ar`/`reasons_en` in `guard/reasons.py` for API consumers). Updated `docs/CONTRACTS.md` §4 and `AGENTS.md`.
- **Consequences:** Single consistent language across all UI, reports, and model explanations; removes Arabic font/RTL drift.

### 8. Contract bindings & extra reason codes (`B-06`)
- **Decision:** Added `account_id` and `beneficiary_id` to `AuthorizeRequest`, bound `account_id`, `beneficiary_id`, and `op_type` into Ed25519 `X-Guard-Token` (`TOKEN_REQUIRED_FIELDS`), and formally recorded `UNAUTHORIZED_EMITTER`, `DUAL_APPROVAL_MISSING`, `CHAIN_MISMATCH`, and `OP_NOT_ALLOWED` in `docs/CONTRACTS.md` §6.

### 9. Sensitive operations routing (`B-09`)
- **Decision:** Added `grant_permission`, `change_limit`, and `add_beneficiary_bulk` to `payments_svc.allowed_ops` and `workflows` in `guard/policies.yaml` so Step 5 human review (`SENSITIVE_OP -> HOLD`) is reachable via `POST /authorize`.

### 10. 4-Network Compose isolation, `guard_redis`, least-privilege `LOGIN` roles, and proxy secret (`FG-01`–`FG-05`)
- **Decision:** Segmented Docker Compose into `bank_net`, `guard_internal` (`internal: true`), `attest_internal` (`internal: true`), and `signer_internal` (`internal: true`); isolated guard/signer security state into ACL-protected `guard_redis`; enabled `LOGIN` Postgres roles (`bank_app`, `guard_app`, `dashboard_ro`); added nginx `X-Proxy-Secret` + CRL + anchored CN regex; and built per-service bank image targets for unique digests in `guard/trusted_images.lock.json`.


