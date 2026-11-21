# دليل التثبيت والتشغيل (Setup & Docker Guide)

هذا الدليل لكل أعضاء الفريق ولوكلاء البرمجة (AI agents). اتبعه بالترتيب على جهاز جديد. الأوامر مكتوبة لـ PowerShell على Windows، ومعها البديل لـ Linux/macOS عند الاختلاف.

> **للوكيل (AI agent):** اقرأ هذا الملف قبل تشغيل أي أمر. لا تشغّل `docker compose down -v` ولا تحذف volumes إلا إذا طلب المستخدم ذلك صراحة، لأنه يمسح قاعدة البيانات. شغّل الاختبارات بـ `python -P -m pytest` حتى تطابق CI.

---

## 1. المتطلبات

| الأداة | الإصدار | ملاحظات |
| --- | --- | --- |
| Git | أي إصدار حديث | [git-scm.com](https://git-scm.com) |
| Python | **3.11** بالضبط | الإصدارات الأحدث غير مختبرة. تحقق: `python --version` |
| Docker Desktop | Docker 29+ و Compose v2 | يجب أن يكون **قيد التشغيل** قبل أي أمر `docker`. تحقق: `docker compose version` |
| GNU Make | اختياري | غير موجود افتراضياً على Windows. كل أمر `make` له مقابل `docker compose` في القسم 6 |

الموارد المقترحة لـ Docker Desktop: 4 GB RAM على الأقل، و 6 GB مساحة للصور (الصور الأربع حوالي 2.4 GB).

## 2. تنزيل المشروع

```powershell
git clone https://github.com/thaerbayyri/Mizan.git
cd Mizan
```

إذا ظهر الخطأ `detected dubious ownership` (يحدث على أقراص لا تسجّل الملكية مثل بعض الأقراص الخارجية)، شغّل الأمر الذي يقترحه git مع مسار مجلدك:

```powershell
git config --global --add safe.directory D:/Mizan
```

## 3. ملف الإعدادات `.env`

```powershell
Copy-Item .env.example .env
```

Linux/macOS: `cp .env.example .env`

| المتغير | القيمة الافتراضية | المعنى |
| --- | --- | --- |
| `POSTGRES_USER` | `flowguard` | مستخدم قاعدة البيانات |
| `POSTGRES_PASSWORD` | `change-me-local-only` | كلمة مرور محلية فقط، للتجربة |
| `POSTGRES_DB` | `flowguard` | اسم قاعدة البيانات |
| `REDIS_URL` | `redis://localhost:6379/0` | عنوان Redis من جهازك |
| `SIGNER_MODE` | `legacy` | `legacy` بدون حارس (خط الأساس)، `guarded` مع الحارس |

الملف `.env` مستثنى من git. لا ترفعه، ولا تضع فيه أسراراً حقيقية.

## 4. بيئة Python للتطوير المحلي

لازمة لتشغيل الاختبارات و ruff على جهازك (الحاويات لا تحتاجها).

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

إذا رفض PowerShell تشغيل `Activate.ps1`، شغّل مرة واحدة: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

`pip install -e ".[dev]"` يثبّت كل مكتبات المشروع من `pyproject.toml` ومعها أدوات التطوير: pytest و pytest-asyncio و fakeredis و ruff و locust.

## 5. الاختبارات والفحص

```powershell
python -P -m pytest -m "not integration"     # كل اختبارات الوحدات، بنفس طريقة CI
python -P -m pytest tests/unit/test_contracts.py::test_event_example_is_valid   # اختبار واحد
python -m ruff check .                        # الفحص
python -m ruff format --check .               # التنسيق (للإصلاح: python -m ruff format .)
```

- `-P` يمنع Python من إضافة المجلد الحالي لمسار الاستيراد، فتظهر نفس أخطاء CI عندك قبل أن ترفع.
- الاختبارات التي تحتاج Docker تُعلَّم بـ `@pytest.mark.integration` وتُشغَّل بـ `python -P -m pytest -m integration` بعد تشغيل الحاويات.
- CI على GitHub (`.github/workflows/ci.yml`) يشغّل ruff والاختبارات على كل PR. لا يُدمج PR إلا إذا نجح.

## 6. Docker: التشغيل اليومي

| المطلوب | بـ make | بدون make (PowerShell) |
| --- | --- | --- |
| بناء كل الصور | `make build` | `docker compose --profile attack build` |
| تشغيل كل الخدمات | `make up` | `docker compose up -d --build` |
| حالة الحاويات | `make ps` | `docker compose --profile attack ps` |
| السجلات (logs) | `make logs` | `docker compose logs -f` أو `docker compose logs -f guard` |
| تشغيل المهاجم | `make attack-up` | `docker compose --profile attack up -d --build rogue` |
| تشغيل المحاكي مرة واحدة | — | `docker compose --profile sim run --rm simulator` |
| إيقاف كل شيء (البيانات تبقى) | `make down` | `docker compose --profile attack --profile sim down` |
| تنزيل الصور الجاهزة مسبقاً | `make prefetch` | `docker compose --profile attack pull --ignore-buildable` |

أول `up` يأخذ عدة دقائق لأنه يبني الصور. بعدها يكون سريعاً. انتظر حوالي دقيقة حتى تصبح كل الحاويات `healthy` في `docker compose ps`.

**تصفير قاعدة البيانات (يمسح كل البيانات):** `docker compose down -v`. استخدمه فقط عندما تغيّر `infra/sql/init.sql`، لأن Postgres يقرأ هذا الملف عند أول تشغيل فقط.

## 7. الخدمات والمنافذ

| الخدمة | الصورة | الشبكات | من جهازك | المسؤول |
| --- | --- | --- | --- | --- |
| redis | `redis:7` | الاثنتان | `localhost:6379` | SEC-3 |
| postgres | `postgres:16` | الاثنتان | `localhost:5432` | SEC-3 |
| payments_svc | bank | bank_net، guard_internal | http://localhost:8001/health | SEC-4 (thaer) |
| approvals_svc | bank | bank_net | داخلي فقط | SEC-4 (thaer) |
| limits_svc | bank | bank_net | داخلي فقط | SEC-4 (thaer) |
| payroll_svc | bank | bank_net، guard_internal | داخلي فقط | SEC-2 (omar) |
| signer_gateway | bank | bank_net | داخلي فقط | SEC-1 (omar) |
| signer_nginx | `nginx:1.27-alpine` | الاثنتان | داخلي فقط (8443) | SEC-1 (omar) |
| docker-proxy | `tecnativa/docker-socket-proxy` | guard_internal | داخلي فقط | SEC-1 (omar) |
| guard | guard | guard_internal **فقط** | عبر guard_nginx | SEC-4 (thaer) |
| guard_nginx | `nginx:1.27-alpine` | الاثنتان | http://localhost:8443/health | SEC-1 (omar) |
| dashboard | dashboard | الاثنتان | http://localhost:8501/health | AI-1 (tema) |
| simulator | bank | bank_net | profile `sim`، مرة واحدة | AI-1 (tema) |
| rogue | rogue (alpine) | الاثنتان | profile `attack` | SEC-4 (thaer) |

**قاعدة العزل:** الحارس على شبكة `guard_internal` وحدها، ولا يصل إليه أحد إلا عبر `guard_nginx`. هذا جزء من التصميم الأمني، فلا تضف `guard` إلى `bank_net`.

## 8. الصور (images)

| الصورة | Dockerfile | المكتبات | الحجم التقريبي |
| --- | --- | --- | --- |
| `flowguard/bank:dev` | `bank/Dockerfile` | `infra/docker/requirements-bank.txt` | 300 MB |
| `flowguard/guard:dev` | `guard/Dockerfile` | `requirements-guard.txt` (+ numpy، pandas، scikit-learn) | 1 GB |
| `flowguard/dashboard:dev` | `dashboard/Dockerfile` | `requirements-dashboard.txt` (+ streamlit) | 900 MB |
| `flowguard/rogue:dev` | `simulator/attacks/rogue/Dockerfile` | fastapi، uvicorn، httpx فقط | 120 MB |

- كل الصور تُبنى من جذر المستودع، والملف `.dockerignore` يستثني `.env` و `infra/secrets` و `plan` و `docs`.
- صور bank و guard و dashboard تعمل بمستخدم غير root (uid 10001).
- صورة rogue مختلفة عمداً (أساس alpine) حتى لا تطابق بصمتها قائمة الصور المعتمدة أبداً.
- **إصدارات المكتبات مثبّتة.** إذا أضفت مكتبة أو غيّرت إصداراً: عدّل ملف `infra/docker/requirements-*.txt` المناسب، وأضفها إلى `pyproject.toml` أيضاً، ثم ابنِ بدون cache وتأكد أن البناء ينجح:

```powershell
docker compose --profile attack build --no-cache
```

## 9. استبدال الخدمة المؤقتة بالخدمة الحقيقية

كل حاوية تشغّل الآن `infra/docker/placeholder.py`، وهي ترد على `GET /health` فقط. عندما تكتب خدمتك الحقيقية:

1. اكتب التطبيق في ملفك، مثلاً `bank/payments_svc.py`، وفيه كائن FastAPI اسمه `app` ومسار `/health` يرجع 200.
2. في `docker-compose.yml`، أضف إلى مدخل خدمتك فقط:

```yaml
  payments_svc:
    <<: *bank-svc
    command: ["uvicorn", "bank.payments_svc:app", "--host", "0.0.0.0", "--port", "8000"]
```

3. ابنِ وشغّل خدمتك وحدها: `docker compose up -d --build payments_svc`
4. تحقق: `docker compose ps payments_svc` يجب أن تكون `healthy`.

- **المنفذ الداخلي 8000** لكل خدمات Python، لأن فحص الصحة يطلب `http://localhost:8000/health`.
- **اللوحة (tema):** Streamlit يعمل على 8501. غيّر `command` إلى `streamlit run dashboard/app.py --server.port 8501`، والمنفذ إلى `"8501:8501"`، وفحص الصحة إلى `http://localhost:8501/_stcore/health`.
- **mTLS (omar، P2-C):** إعدادات nginx في `infra/nginx/guard.conf` و `signer.conf` حالياً HTTP عادي على 8443. أضف الشهادات من `infra/secrets/` وأضف `ssl_verify_client on`.
- عدّل مدخل خدمتك أنت فقط في `docker-compose.yml`. أي تغيير في مدخل غيرك يُطلب من صاحبه.

## 10. حل المشكلات

| المشكلة | السبب | الحل |
| --- | --- | --- |
| `failed to connect to the docker API ... dockerDesktopLinuxEngine` | Docker Desktop متوقف | شغّل Docker Desktop وانتظر حتى يجهز |
| `env file ... .env not found` | لم تنسخ `.env` | القسم 3 |
| `port is already allocated` | برنامج آخر يستخدم 5432 أو 6379 أو 8001 أو 8443 أو 8501 | أوقفه، أو غيّر المنفذ الأيسر في `ports:` على جهازك فقط |
| nginx `unhealthy` | `localhost` داخل alpine يذهب إلى IPv6 | الفحص يستخدم `127.0.0.1`، فلا ترجعه إلى `localhost` |
| فشل البناء أثناء `pip install` | إصدار غير متوافق | تأكد أن الإصدارات مثبّتة، ثم `build --no-cache` |
| `ModuleNotFoundError: No module named 'bank'` | تشغيل pytest من خارج الجذر، أو إعداد قديم | شغّل من جذر المستودع بـ `python -P -m pytest`. الإعداد `pythonpath = ["."]` موجود في `pyproject.toml` |
| `make: command not found` | Make غير مثبّت على Windows | استخدم أوامر القسم 6، أو ثبّته: `choco install make` أو عبر WSL |
| الحاوية تعيد التشغيل باستمرار | خطأ في كود الخدمة | `docker compose logs <service>` لرؤية الخطأ |
| تغيير `init.sql` لا يظهر | Postgres يقرؤه عند أول تشغيل فقط | `docker compose down -v` ثم `up` (يمسح البيانات) |
| مشاكل نهايات الأسطر في السكربتات | CRLF على Windows | `.gitattributes` يفرض LF. بعد الاستنساخ لا تغيّر `core.autocrlf` |

## 11. سير العمل لكل مهمة

1. `git checkout main && git pull`
2. أنشئ فرعك باسم المهمة كما في ملفك `plan/<name>-tasks/TASKS.md`، مثلاً `git checkout -b sec1/certs`
3. الصق `plan/<name>-tasks/ROLE_PROMPT.md` في وكيل البرمجة، ثم برومبت المهمة من `plan/tasks/phase*/`
4. بعد التنفيذ شغّل: الاختبارات والفحص (القسم 5)، وإذا لمست Docker: `docker compose up -d --build` وتأكد أن كل الحاويات `healthy`
5. ارفع الفرع وافتح PR إلى `main` بعنوان `P<n>-<x>: <المهمة>`، وانتظر نجاح CI

القواعد الكاملة لكل الوكلاء في [`AGENTS.md`](../AGENTS.md).
