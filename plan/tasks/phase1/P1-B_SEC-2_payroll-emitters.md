# P1-B · خدمة الرواتب ومراجعة الأحداث

| | |
| --- | --- |
| **العضو المسؤول** | SEC-2 |
| **المرحلة** | 1: البنك الوهمي والبيانات (21 تشرين الثاني، 12:00 إلى 22:00) |
| **البوابة التي تخدمها** | G1 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `sec2/payroll` |
| **يعتمد على** | P1-A (يمكن البدء عند دمج `service_base.py`) |

---

## 1. قبل أن تبدأ

- [ ] **P1-A** · خدمات البنك ومسجّل الأحداث (M1) (SEC-4 (ثائر)) مدمجة في `main`. الملف: `phase1/P1-A_SEC-4_bank-services.md`
- [ ] ملاحظة: P1-A (يمكن البدء عند دمج `service_base.py`)
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b sec2/payroll
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P1-B: خدمة الرواتب ومراجعة الأحداث`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (SEC-2, files you own: bank/payroll_svc.py, tests/unit/test_emitters.py,
tests/integration/test_payroll.py):

1. payroll_svc: POST /salary-batches {account_id, total_jod, employees_count, actor_id}
   -> emits CREATED and VALIDATED with op_type salary_batch and channel payroll; then the same
   approve / check-limits / submit flow as payments (reuse bank/common).
2. tests/unit/test_emitters.py: a static check that walks every service module and asserts that
   each service only ever emits event types allowed for it by guard/policies.yaml
   (workflows.*.emitters). Implement it by unit-testing each service's emit helper with a fake bus.
3. Review the events emitted by payments/approvals/limits from P1-A against docs/CONTRACTS.md.
   If you find a mismatch, do not edit their files — list them in your summary for SEC-4.

Verify: pytest tests/unit/test_emitters.py && pytest -m integration tests/integration/test_payroll.py
```

## 4. التحقق (تشغّله أنت)

```bash
pytest tests/unit/test_emitters.py && pytest -m integration tests/integration/test_payroll.py
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- لا توجد مهمة تنتظر هذه المهمة مباشرة. أبلغ القائد SEC-4 عند الدمج.

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
