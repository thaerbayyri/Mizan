# التشغيل بدون إنترنت وعلى جهاز نظيف (`docs/OFFLINE.md`)

## 1. التجهيز المسبق (قبل فصل الإنترنت)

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

## 2. التشغيل النظيف للتحقق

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

## 3. ملاحظات موثّقة حول Windows وDocker Offline

- **MSYS2 / Git Bash داخل الـ sandbox:** تشغيل `infra/certs/gen_certs.sh` يتطلب تشغيل Git Bash خارج العزل لتجنّب خطأ `NtCreateDirectoryObject`، وتم ضبط `cygpath -m` لتحويل المسارات.
- **استدعاء `httpx` مع mTLS:** يجب بناء `ssl.SSLContext` باستخدام `load_cert_chain(...)` بدلاً من `cert=(crt, key)` في `httpx >= 0.28`.
- **تثبيت حزم Docker بدون إنترنت:** كل التبعيات مثبّتة الإصدارات في `infra/docker/requirements-*.txt`.
