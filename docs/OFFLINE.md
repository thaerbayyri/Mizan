# Offline and Clean-Machine Run (`docs/OFFLINE.md`)

## 1. Preparation (Before Going Offline)

```bash
# Bash / Git Bash
make prefetch
docker compose --profile attack build
pip download -d .cache/wheels -r infra/docker/requirements-guard.txt -r infra/docker/requirements-dashboard.txt
```

```powershell
# PowerShell (Windows)
docker compose --profile attack pull --ignore-buildable
docker compose --profile attack build
.\.venv\Scripts\python.exe -m pip download -d .cache\wheels -r infra\docker\requirements-guard.txt -r infra\docker\requirements-dashboard.txt
```

## 2. Clean Verification Run

```bash
# Git Bash / WSL
bash scripts/clean_run.sh
```

```powershell
# PowerShell equivalent
.\.venv\Scripts\python.exe -m guard.anomaly.evaluate
.\.venv\Scripts\python.exe scripts/run_all_scenarios.py
.\.venv\Scripts\python.exe -P -m pytest tests/redteam
.\.venv\Scripts\python.exe scripts/run_guarded.py --duration 5 --rate 10 --seed 42
.\.venv\Scripts\python.exe scripts/report.py
.\.venv\Scripts\python.exe -P -m pytest tests/unit/test_numbers_consistency.py
.\.venv\Scripts\python.exe -m ruff check .
```

## 3. Notes on Windows and Docker Offline

- **MSYS2 / Git Bash inside the sandbox:** Running `infra/certs/gen_certs.sh` requires running Git Bash outside the sandbox to avoid `NtCreateDirectoryObject` errors; `cygpath -m` is configured for path conversion.
- **Calling `httpx` with mTLS:** Construct an `ssl.SSLContext` using `load_cert_chain(...)` instead of `cert=(crt, key)` in `httpx >= 0.28`.
- **Installing Docker packages offline:** All dependencies are pinned to exact versions in `infra/docker/requirements-*.txt`.
