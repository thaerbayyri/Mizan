# Decisions

Record any deviation from docs/SPEC.md here (date, decision, reason).

## 2026-11-21 · Docker stack with placeholder apps (SEC-4)

- Every app container runs `infra/docker/placeholder.py` (GET `/health`) until its owner ships the real app, so `make up` starts the full topology healthy from day one. Owners swap their entry's `command:` in `docker-compose.yml`.
- Three images: `bank` (all bank services, signer, simulator), `guard` (adds numpy/pandas/scikit-learn), `dashboard` (adds Streamlit). Deps per image live in `infra/docker/requirements-*.txt` instead of installing the whole `pyproject.toml`, to keep images small.
- `rogue` uses a different base (`python:3.11-alpine`) so its image id can never match the pinned allowlist.
- nginx fronts are plain HTTP on 8443 for now; SEC-1 adds mTLS in P2-C. Healthchecks use `127.0.0.1` because Alpine resolves `localhost` to IPv6 first.
- Pre-created entries for teammates (owner in each comment): signer_gateway, signer_nginx, guard_nginx, docker-proxy (SEC-1), payroll_svc (SEC-2), dashboard and simulator (AI-1).
- Image dependencies are pinned in `infra/docker/requirements-*.txt`: an unpinned no-cache build backtracked to an old pandas source release and failed. Bump pins deliberately, then rebuild with `--no-cache`.
