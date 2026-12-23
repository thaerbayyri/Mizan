# Setup & Docker Guide

This guide is for all team members and AI coding agents. Follow it in order on a new machine. Commands are shown for PowerShell on Windows, with Linux/macOS alternatives where they differ.

> **For AI agents:** Read this file before running any command. Never run `docker compose down -v` or delete volumes unless the user explicitly asks, because it wipes the database. Run tests with `python -P -m pytest` to match CI.

---

## 1. Prerequisites

| Tool | Version | Notes |
| --- | --- | --- |
| Git | Any recent version | [git-scm.com](https://git-scm.com) |
| Python | **3.11** exactly | Newer versions are untested. Check: `python --version` |
| Docker Desktop | Docker 29+ and Compose v2 | Must be **running** before any `docker` command. Check: `docker compose version` |
| GNU Make | Optional | Not installed by default on Windows. Every `make` command has a `docker compose` equivalent in Section 6 |

Recommended Docker Desktop resources: at least 4 GB RAM and 6 GB disk space for images (the four images total roughly 2.4 GB).

## 2. Clone the Repository

```powershell
git clone https://github.com/thaerbayyri/Mizan.git
cd Mizan
```

If you see `detected dubious ownership` (common on drives that don't record ownership, such as some external drives), run the command git suggests with your folder path:

```powershell
git config --global --add safe.directory D:/Mizan
```

## 3. Environment File `.env`

```powershell
Copy-Item .env.example .env
```

Linux/macOS: `cp .env.example .env`

| Variable | Default | Meaning |
| --- | --- | --- |
| `POSTGRES_USER` | `flowguard` | Database user |
| `POSTGRES_PASSWORD` | `change-me-local-only` | Local-only password for development |
| `POSTGRES_DB` | `flowguard` | Database name |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis URL from the host |
| `SIGNER_MODE` | `legacy` | `legacy` without guard (baseline), `guarded` with guard |

`.env` is gitignored. Never commit it and never put real secrets in it.

## 4. Python Environment for Local Development

Required to run tests and ruff locally (containers do not need it).

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

Linux/macOS:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

If PowerShell blocks `Activate.ps1`, run once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

`pip install -e ".[dev]"` installs all project libraries from `pyproject.toml` plus dev tools: pytest, pytest-asyncio, fakeredis, ruff, and locust.

## 5. Tests and Linting

```powershell
python -P -m pytest -m "not integration"     # All unit tests, matching CI
python -P -m pytest tests/unit/test_contracts.py::test_event_example_is_valid   # Single test
python -m ruff check .                        # Lint
python -m ruff format --check .               # Formatting check (fix with: python -m ruff format .)
```

- `-P` prevents Python from adding the current directory to `sys.path`, so CI import issues show up locally before pushing.
- Tests requiring Docker are marked `@pytest.mark.integration` and run with `python -P -m pytest -m integration` after containers are up.
- GitHub CI (`.github/workflows/ci.yml`) runs ruff and tests on every PR. No PR merges unless CI passes.

## 6. Docker: Daily Operations

| Task | With `make` | Without `make` (PowerShell) |
| --- | --- | --- |
| Build all images | `make build` | `docker compose --profile attack build` |
| Start all services | `make up` | `docker compose up -d --build` |
| Container status | `make ps` | `docker compose --profile attack ps` |
| Logs | `make logs` | `docker compose logs -f` or `docker compose logs -f guard` |
| Start attacker | `make attack-up` | `docker compose --profile attack up -d --build rogue` |
| Run simulator once | — | `docker compose --profile sim run --rm simulator` |
| Stop everything (keeps data) | `make down` | `docker compose --profile attack --profile sim down` |
| Pre-pull base images | `make prefetch` | `docker compose --profile attack pull --ignore-buildable` |

The first `up` takes several minutes to build images; subsequent runs are fast. Wait about a minute until every container reports `healthy` in `docker compose ps`.

**Reset database (wipes all data):** `docker compose down -v`. Use only when changing `infra/sql/init.sql`, because Postgres reads that file only on first initialization.

## 7. Services and Ports

| Service | Image | Networks | From Host | Owner |
| --- | --- | --- | --- | --- |
| redis | `redis:7` | Both | `localhost:6379` | SEC-3 |
| postgres | `postgres:16` | Both | `localhost:5432` | SEC-3 |
| payments_svc | bank | bank_net, guard_internal | http://localhost:8001/health | SEC-4 (thaer) |
| approvals_svc | bank | bank_net | Internal only | SEC-4 (thaer) |
| limits_svc | bank | bank_net | Internal only | SEC-4 (thaer) |
| payroll_svc | bank | bank_net, guard_internal | Internal only | SEC-2 (omar) |
| signer_gateway | bank | bank_net | Internal only | SEC-1 (omar) |
| signer_nginx | `nginx:1.27-alpine` | Both | Internal only (8443) | SEC-1 (omar) |
| docker-proxy | `tecnativa/docker-socket-proxy` | guard_internal | Internal only | SEC-1 (omar) |
| guard | guard | guard_internal **only** | via guard_nginx | SEC-4 (thaer) |
| guard_nginx | `nginx:1.27-alpine` | Both | http://localhost:8443/health | SEC-1 (omar) |
| dashboard | dashboard | Both | http://localhost:8501/health | AI-1 (tema) |
| simulator | bank | bank_net | profile `sim`, one-shot | AI-1 (tema) |
| rogue | rogue (alpine) | Both | profile `attack` | SEC-4 (thaer) |

**Isolation rule:** The guard lives exclusively on `guard_internal` and is reachable only through `guard_nginx`. This is a core security invariant — never attach `guard` to `bank_net`.

## 8. Images

| Image | Dockerfile | Libraries | Approx. Size |
| --- | --- | --- | --- |
| `flowguard/bank:dev` | `bank/Dockerfile` | `infra/docker/requirements-bank.txt` | 300 MB |
| `flowguard/guard:dev` | `guard/Dockerfile` | `requirements-guard.txt` (+ numpy, pandas, scikit-learn) | 1 GB |
| `flowguard/dashboard:dev` | `dashboard/Dockerfile` | `requirements-dashboard.txt` (+ streamlit) | 900 MB |
| `flowguard/rogue:dev` | `simulator/attacks/rogue/Dockerfile` | fastapi, uvicorn, httpx only | 120 MB |

- All images build from the repo root; `.dockerignore` excludes `.env`, `infra/secrets`, `plan`, and `docs`.
- Bank, guard, and dashboard images run as a non-root user (UID 10001).
- The `rogue` image is deliberately different (alpine base) so its digest can never match the pinned allowlist.
- **Dependencies are pinned.** If you add or bump a dependency, update both the matching `infra/docker/requirements-*.txt` file and `pyproject.toml`, then verify with `--no-cache`:

```powershell
docker compose --profile attack build --no-cache
```

## 9. Replacing Placeholder Services with Real Services

Each container currently runs `infra/docker/placeholder.py`, which only serves `GET /health`. When you implement your real service:

1. Implement the FastAPI app in your file (e.g., `bank/payments_svc.py`) with an `app` object and a `/health` route returning 200.
2. In `docker-compose.yml`, add `command:` to your service entry only:

```yaml
  payments_svc:
    <<: *bank-svc
    command: ["uvicorn", "bank.payments_svc:app", "--host", "0.0.0.0", "--port", "8000"]
```

3. Build and start your service alone: `docker compose up -d --build payments_svc`
4. Verify: `docker compose ps payments_svc` must show `healthy`.

- **Internal port 8000** is used by all Python services because healthchecks hit `http://localhost:8000/health`.
- **Dashboard (tema):** Streamlit runs on 8501. Set `command` to `streamlit run dashboard/app.py --server.port 8501`, ports to `"8501:8501"`, and healthcheck to `http://localhost:8501/_stcore/health`.
- **mTLS (omar, P2-C):** `infra/nginx/guard.conf` and `signer.conf` start as plain HTTP on 8443. Add certs from `infra/secrets/` and enable `ssl_verify_client on`.
- Edit only your own service entry in `docker-compose.yml`. Any change to another service requires asking its owner.

## 10. Troubleshooting

| Issue | Cause | Solution |
| --- | --- | --- |
| `failed to connect to the docker API ... dockerDesktopLinuxEngine` | Docker Desktop is stopped | Start Docker Desktop and wait until ready |
| `env file ... .env not found` | `.env` not copied | Section 3 |
| `port is already allocated` | Another app is using 5432, 6379, 8001, 8443, or 8501 | Stop it, or change the host (left) port in `ports:` locally |
| nginx `unhealthy` | `localhost` inside alpine resolves to IPv6 | Healthcheck uses `127.0.0.1` — do not switch back to `localhost` |
| Build fails during `pip install` | Incompatible version | Ensure versions are pinned, then run `build --no-cache` |
| `ModuleNotFoundError: No module named 'bank'` | Running pytest outside repo root or stale config | Run from repo root with `python -P -m pytest` (`pythonpath = ["."]` is in `pyproject.toml`) |
| `make: command not found` | Make not installed on Windows | Use Section 6 commands, or install via `choco install make` / WSL |
| Container keeps restarting | Error in service code | Check `docker compose logs <service>` |
| Changes to `init.sql` not reflected | Postgres reads it only on first init | `docker compose down -v` then `up` (wipes data) |
| Line-ending issues in scripts | CRLF on Windows | `.gitattributes` enforces LF; do not override `core.autocrlf` after cloning |

## 11. Workflow Per Task

1. `git checkout main && git pull`
2. Create your task branch as listed in `plan/<name>-tasks/TASKS.md`, e.g., `git checkout -b sec1/certs`
3. Paste `plan/<name>-tasks/ROLE_PROMPT.md` into your coding agent, then the task prompt from `plan/tasks/phase*/`
4. After implementation, run tests and lint (Section 5). If you touched Docker, run `docker compose up -d --build` and confirm all containers are `healthy`
5. Push your branch and open a PR to `main` titled `P<n>-<x>: <task>`, and wait for CI to pass

Full rules for all agents are in [`AGENTS.md`](../AGENTS.md).
