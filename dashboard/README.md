# `dashboard/` — Bank Managers Center (:8501) & Adversary Console (:8502)

## Interface
- `app.py`: Bank Managers Center (`127.0.0.1:8501`, English LTR) showing signer telemetry, loss comparison SVG, decision breakdown, circuit breaker controls, human review queue, and hash-chained audit verification.
- `attacker_app.py`: Adversary Console (`127.0.0.1:8502`, `attack` profile only) dispatching unauthorized attacks via `rogue`.
- `components/{helpers,rogue_client,styles}.py`: mTLS + `X-Admin-Token` API clients, read-only DB queries (`dashboard_ro`, 3 s timeouts), URL sanitization, and unified semantic CSS tokens.

## Invariants
- Runs as non-root `dashuser` with `HEALTHCHECK` on `/_stcore/health`.
- Never silences API/DB failures into green `0.000 JOD` / `NORMAL` displays; surfaces explicit error/unavailable banners.
- All dynamic values and external URLs are HTML-escaped and scheme-validated (`http`/`https`).

## Side Effects
- Read-only Postgres queries (`dashboard_ro`); authenticated `POST /review/{id}` and `POST /breaker/reset` calls through `guard_nginx:8443`.

## Verification
- `python -P -m pytest tests/unit/test_dashboards.py -v`
