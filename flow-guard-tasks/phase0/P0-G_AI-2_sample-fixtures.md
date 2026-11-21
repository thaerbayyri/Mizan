# P0-G · عينة الأحداث اليدوية

| | |
| --- | --- |
| **العضو المسؤول** | AI-2 |
| **المرحلة** | 0: الأساس المشترك (21 تشرين الثاني، 08:30 إلى 12:00) |
| **البوابة التي تخدمها** | G0 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `ai2/fixtures` |
| **يعتمد على** | P0-B |

---

## 1. قبل أن تبدأ

- [ ] **P0-B** · ملف العقود المشتركة (SEC-4 (ثائر)) مدمجة في `main`. الملف: `phase0/P0-B_SEC-4_contracts.md`
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b ai2/fixtures
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P0-G: عينة الأحداث اليدوية`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (AI-2, files you own: tests/fixtures/sample_events.json, tests/fixtures/make_samples.py,
tests/unit/test_fixtures.py):

Create a small hand-designed dataset so the AI team can write code before the real simulator
data exists. make_samples.py (deterministic, --seed) writes sample_events.json containing ~200
payments as full event chains following docs/CONTRACTS.md (no signatures needed — sig = "unsigned"):
- 170 normal outgoing_transfer payments in business hours, maker != checker, known pairs,
  realistic amounts per channel (CliQ small, RTGS medium, SWIFT large), payments > 50,000 JOD
  have two approvals from distinct checkers.
- 20 salary_batch payments from payroll_svc.
- 10 labelled anomalies in a separate key "anomalies": 5 collusion-style (new maker/checker pair,
  02:30 Amman time, new beneficiaries) and 5 bursts of small payments from many accounts within
  3 minutes.
Each payment has a "label" field: "normal" | "collusion" | "smurfing".

Tests: every normal chain has states in exact order; timestamps increase; contract validation
using bank/common/contracts.py passes.

Verify: python tests/fixtures/make_samples.py && pytest tests/unit/test_fixtures.py
```

## 4. التحقق (تشغّله أنت)

```bash
python tests/fixtures/make_samples.py && pytest tests/unit/test_fixtures.py
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P1-G** · رموز الأحداث ونسخة Markov الأولى (AI-2)
- **P1-H** · الخصائص ونسخة Isolation Forest الأولى (AI-3)

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
