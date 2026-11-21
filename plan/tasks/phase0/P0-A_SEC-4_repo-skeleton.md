# P0-A · هيكل المستودع (M0)

| | |
| --- | --- |
| **العضو المسؤول** | SEC-4 (ثائر) |
| **المرحلة** | 0: الأساس المشترك (21 تشرين الثاني، 08:30 إلى 12:00) |
| **البوابة التي تخدمها** | G0 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `main` مباشرة، لأن المستودع لم يُنشأ بعد. هذا الاستثناء الوحيد |
| **يعتمد على** | لا شيء |

---

## 1. قبل أن تبدأ

- [ ] لا يعتمد على أي مهمة أخرى. يمكنك البدء فوراً.
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.

### تعليمات خاصة بهذه المهمة

**قبل التشغيل:** انسخ الملفات الثلاثة إلى `docs/`:
- `flow-guard-claude-code-prompt.md` باسم `docs/SPEC.md`
- `flow-guard-team-tasks.md` باسم `docs/TEAM_TASKS.md`
- `flow-guard-build-sequence.md` باسم `docs/BUILD_SEQUENCE.md`

لا تلصق المقدمة الثابتة هنا، لأن ملف `CONTRACTS.md` غير موجود بعد. الصق هذا البرومبت وحده.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
# أنشئ المستودع على GitHub، ثم:
git clone <repo-url> flow-guard && cd flow-guard
mkdir -p docs
# انسخ الملفات الثلاثة إلى docs/ كما في قسم «قبل التشغيل»
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كما هو** في الوكيل. هذه المهمة لا تستخدم المقدمة الثابتة لأن `docs/CONTRACTS.md` غير موجود بعد.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P0-A: هيكل المستودع (M0)`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

## 3. البرومبت

```text
Read docs/SPEC.md, docs/TEAM_TASKS.md and docs/BUILD_SEQUENCE.md fully.

Task: implement ONLY milestone M0 (skeleton) from docs/SPEC.md. Other team members will build
the components in parallel, so you must NOT implement any business logic.

Create:
1. The full directory tree from SPEC section 3. For every Python module in that tree, create the
   file with a module docstring stating its purpose and owner, e.g.
   """State machine for payment workflows. Owner: SEC-2. See docs/SPEC.md §5.4."""
   and nothing else. Owners are in docs/TEAM_TASKS.md.
2. pyproject.toml: Python 3.11, dependencies from SPEC §2 (fastapi, uvicorn[standard], pydantic>=2,
   httpx, redis, psycopg[binary], cryptography, pyyaml, numpy, pandas, pyarrow, scikit-learn,
   joblib, faker, streamlit; dev: pytest, pytest-asyncio, fakeredis, ruff, locust).
   Configure ruff (line-length 100) and pytest (markers: integration, scenario).
3. .gitignore including infra/secrets/, data/sim/, guard/anomaly/models/*.joblib, results/, .venv.
4. docker-compose.yml with ONLY redis:7 and postgres:16 (healthchecks, named volumes,
   env from .env.example). Leave clearly commented placeholders for the other services.
5. .env.example with POSTGRES_USER/PASSWORD/DB, REDIS_URL, SIGNER_MODE=legacy.
6. Makefile with targets from SPEC §7. Implemented now: setup (creates infra/secrets and calls
   the cert/key scripts if they exist), up, down, logs, test (pytest -m "not integration"),
   test-int, lint, fmt. Other targets print "not implemented yet (owner: X)" and exit 1.
7. tests/conftest.py with a fakeredis fixture and a `policy` fixture loading guard/policies.yaml
   (skip if missing).
8. guard/policies.yaml exactly as in SPEC §5.10.
9. .github/workflows/ci.yml: install, ruff, pytest -m "not integration".
10. README.md: short Arabic intro + English quickstart (make setup, make up, make test).

Do not create docs/CONTRACTS.md — that is a separate task.

Verify:
- docker compose up -d && docker compose ps   → redis and postgres healthy
- make lint && make test                       → passes (zero or trivial tests is fine)
Then commit "repo: M0 skeleton".
```

## 4. التحقق (تشغّله أنت)

```bash
- docker compose up -d && docker compose ps   → redis and postgres healthy
- make lint && make test                       → passes (zero or trivial tests is fine)
Then commit "repo: M0 skeleton".
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P0-B** · ملف العقود المشتركة (SEC-4 (ثائر))
- **P0-C** · الشهادات المحلية (SEC-1)
- **P0-E** · مخطط قاعدة البيانات (SEC-3)

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
