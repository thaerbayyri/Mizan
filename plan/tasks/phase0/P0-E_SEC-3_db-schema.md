# P0-E · مخطط قاعدة البيانات

| | |
| --- | --- |
| **العضو المسؤول** | SEC-3 |
| **المرحلة** | 0: الأساس المشترك (21 تشرين الثاني، 08:30 إلى 12:00) |
| **البوابة التي تخدمها** | G0 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `sec3/schema` |
| **يعتمد على** | P0-A |

---

## 1. قبل أن تبدأ

- [ ] **P0-A** · هيكل المستودع (M0) (SEC-4 (ثائر)) مدمجة في `main`. الملف: `phase0/P0-A_SEC-4_repo-skeleton.md`
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b sec3/schema
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P0-E: مخطط قاعدة البيانات`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

## 3. البرومبت

```text
You are working on "Flow Guard" (حارس تسلسل العمليات), a hackathon prototype: an independent
guard service in front of a bank signing gateway that only allows signing when the payment
went through every approval step in order, comes from a trusted service running an approved
image, is within velocity limits, and does not look anomalous.

Before doing anything, read these files fully:
- docs/SPEC.md          (full technical specification — the source of truth)
- docs/CONTRACTS.md     (frozen interfaces between teams — never change them)
- docs/TEAM_TASKS.md    (who owns which file)

Rules:
1. Only create or modify the files listed under "Files you own" in my task. If you need a change
   in a file owned by someone else, STOP and tell me exactly what change is needed instead of
   making it. You may read any file.
2. Never change docs/CONTRACTS.md. If the contract seems wrong, stop and explain why.
3. Python 3.11, type hints everywhere, pydantic v2, small pure functions for rules, ruff clean.
4. Every random process takes --seed (default 42) and is deterministic.
5. Never commit secrets: keys and certs go to infra/secrets/ (gitignored).
6. Every new reason code gets Arabic and English text in guard/reasons.py — if you don't own that
   file, list the codes you need in your final summary.
7. Write tests together with the code. Tests must not require Docker unless marked
   @pytest.mark.integration.
8. First reply with a short plan (files, functions, tests) and wait for my "go".
   After implementing: run `ruff check . && ruff format --check .` and the tests listed under
   "Verify", fix failures, then give me a summary with: files changed, how to run, what is
   left, and any request for other team members.
9. Commit in small logical commits. Message format: "<area>: <what>". Do not push to main.

---
MY TASK:

Task (SEC-3, files you own: infra/sql/init.sql, infra/sql/roles.sql, tests/integration/test_schema.py):

Write PostgreSQL 16 schema (loaded by the postgres container via /docker-entrypoint-initdb.d):
- accounts(id text pk, kind text check in ('individual','company'), daily_limit_jod numeric(18,3),
  balance_jod numeric(18,3) not null)
- beneficiaries(id text pk, iban text not null check (iban ~ '^JO[0-9]{2}[A-Z]{4}[0-9]{22}$'),
  first_seen timestamptz not null, is_attacker boolean not null default false)
- employees(id text pk, role text check in ('maker','checker','reviewer','operator'))
- events(event_id uuid pk, payment_id uuid not null, type text not null, service_id text not null,
  actor_id text, op_type text, channel text, amount_jod numeric(18,3), beneficiary_id text,
  account_id text, ts timestamptz not null, payload jsonb, sig text not null);
  index on (payment_id, ts).
- ledger(id bigserial pk, payment_id uuid unique not null, debit_account text, credit_beneficiary text,
  amount_jod numeric(18,3) check (amount_jod > 0), channel text, signed_at timestamptz,
  mode text check in ('legacy','guarded'))
- audit_log(id bigserial pk, ts timestamptz not null, payment_id uuid, decision text check in
  ('ALLOW','HOLD','BLOCK','FREEZE','BREAKER_RESET','REVIEW'), reason_codes jsonb not null,
  request jsonb not null, prev_hash char(64) not null, hash char(64) not null unique)
- review_queue(id bigserial pk, payment_id uuid not null, reason_codes jsonb, status text check in
  ('pending','approved','rejected') default 'pending', created_at timestamptz default now(),
  reviewers jsonb default '[]')
- A trigger on audit_log that raises on UPDATE or DELETE.

roles.sql: roles bank_app (rw on accounts, beneficiaries, events, ledger), guard_app
(INSERT, SELECT on audit_log; rw review_queue; SELECT events), dashboard_ro (SELECT all).
Superuser keeps full rights (needed for the tampering scenario 12).

Integration test (marked integration): connects to the compose postgres, asserts tables exist,
UPDATE on audit_log as guard_app fails, IBAN check rejects bad values.

Verify: make down && make up && pytest -m integration tests/integration/test_schema.py
```

## 4. التحقق (تشغّله أنت)

```bash
make down && make up && pytest -m integration tests/integration/test_schema.py
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P1-A** · خدمات البنك ومسجّل الأحداث (M1) (SEC-4 (ثائر))
- **P1-C** · بوابة التوقيع بالوضع القديم (SEC-1)
- **P1-D** · سجل التدقيق المتسلسل (SEC-3)

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
