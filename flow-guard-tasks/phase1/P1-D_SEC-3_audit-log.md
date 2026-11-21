# P1-D · سجل التدقيق المتسلسل

| | |
| --- | --- |
| **العضو المسؤول** | SEC-3 |
| **المرحلة** | 1: البنك الوهمي والبيانات (21 تشرين الثاني، 12:00 إلى 22:00) |
| **البوابة التي تخدمها** | G1 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `sec3/audit` |
| **يعتمد على** | P0-E |

---

## 1. قبل أن تبدأ

- [ ] **P0-E** · مخطط قاعدة البيانات (SEC-3) مدمجة في `main`. الملف: `phase0/P0-E_SEC-3_db-schema.md`
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b sec3/audit
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P1-D: سجل التدقيق المتسلسل`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (SEC-3, files you own: guard/audit_log.py, scripts/verify_audit.py,
tests/unit/test_audit_chain.py, tests/scenarios/test_12_audit_tamper.py):

1. guard/audit_log.py:
   - compute_hash(prev_hash, row_without_hash) = sha256(prev_hash + canonical_json(row)).hexdigest()
     using bank/common/canonical.py.
   - append(conn, decision, payment_id, reason_codes, request) -> row: inside a transaction take
     pg_advisory_xact_lock(<constant>), read the last hash (genesis = 64 zeros), insert.
   - head(conn) -> (id, hash).
2. scripts/verify_audit.py [--database-url]: streams rows ordered by id, recomputes the chain,
   prints "OK <n> rows, head=<hash>" or "BROKEN at id=<id>: expected <h1> got <h2>"
   and exits 1. Also detects deleted rows (gap in ids) and reordered rows.
3. Unit tests with an in-memory list implementation of the same hashing functions.
4. Scenario 12 (integration + scenario markers): append 50 rows, then as superuser
   (a) UPDATE one row's decision bypassing the trigger with `SET session_replication_role = replica`,
   (b) DELETE one row; verify_audit must report the exact id each time.

Verify: pytest tests/unit/test_audit_chain.py && pytest -m integration tests/scenarios/test_12_audit_tamper.py
```

## 4. التحقق (تشغّله أنت)

```bash
pytest tests/unit/test_audit_chain.py && pytest -m integration tests/scenarios/test_12_audit_tamper.py
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P2-E** · واجهة الحارس ومنطق القرار (SEC-4 (ثائر))

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
