# Performance Notes (`docs/PERF.md`)

Measured `POST /authorize` via `guard_nginx` (mTLS, 20 Locust users, 15 s): `p50=16.0 ms` · `p95=37.0 ms` · `p99=68.0 ms` · `rps=332.05` · `errors=0` · `requests=4805`.

## Target Status

- **Target:** `/authorize` `p95 < 50 ms` — **PASS (`37.00 ms`)**.

## Key Optimizations Applied

1. **Nginx upstream keep-alive & TLS session cache (`infra/nginx/guard.conf`)** — added `upstream guard_backend` with `keepalive 32`, `proxy_set_header Connection ""`, and `ssl_session_cache shared:SSL:10m` so repeated mTLS calls reuse upstream TCP connections and TLS sessions.
2. **Multi-worker `uvicorn` + pooled PostgreSQL (`guard/Dockerfile`, `bank/common/db.py`)** — 2 worker processes backed by bounded `psycopg_pool` connections while preserving strict linear `pg_advisory_xact_lock` hash chaining on every `audit_log` append (`12,047` rows verified intact).
