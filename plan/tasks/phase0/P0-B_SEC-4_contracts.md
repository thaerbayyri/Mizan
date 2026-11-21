# P0-B · ملف العقود المشتركة

| | |
| --- | --- |
| **العضو المسؤول** | SEC-4 (ثائر) |
| **المرحلة** | 0: الأساس المشترك (21 تشرين الثاني، 08:30 إلى 12:00) |
| **البوابة التي تخدمها** | G0 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `sec4/contracts` |
| **يعتمد على** | P0-A، واجتماع العقود الذي يستغرق 30 دقيقة |

---

## 1. قبل أن تبدأ

- [ ] **P0-A** · هيكل المستودع (M0) (SEC-4 (ثائر)) مدمجة في `main`. الملف: `phase0/P0-A_SEC-4_repo-skeleton.md`
- [ ] ملاحظة: P0-A، واجتماع العقود الذي يستغرق 30 دقيقة
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b sec4/contracts
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P0-B: ملف العقود المشتركة`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task: create docs/CONTRACTS.md — the frozen interfaces between the AI team and the security team.

Source: section 1 of docs/TEAM_TASKS.md (event envelope, training data files, baselines.json,
anomaly interface, reason codes). Copy them precisely, and make them more exact where they are
ambiguous:
- Event envelope: list every field with type, allowed values, and an example. State the canonical
  JSON function and that "sig" is excluded when signing. State that ts is UTC ISO-8601 with
  milliseconds and "Z".
- Allowed (event type -> emitting service) table from SPEC §5.10 workflows.
- Training data: parquet schema (column, dtype), file naming, which days are train/validation/test
  (day_01–12 train, day_13 threshold calibration, day_14 held-out test).
- baselines.json: full JSON Schema (draft 2020-12) plus one complete example.
- Anomaly interface: exact Python signature of AnomalyResult and score(), latency budget 10 ms,
  behavior on exception.
- AuthorizeRequest and AuthorizeResponse: pydantic-style field list from SPEC §5.8.
- Reason codes: table code | Arabic | English | which control emits it, from SPEC §5.8.
- A "Change process" section: changes need approval from SEC-4 and the affected owner.

Also create bank/common/contracts.py containing ONLY pydantic models for Event, AuthorizeRequest,
AuthorizeResponse and AnomalyResult that match the document exactly (no signing logic — SEC-2 owns
signing). Add tests/unit/test_contracts.py that validates the examples from the document.

Verify: pytest tests/unit/test_contracts.py
```

## 4. التحقق (تشغّله أنت)

```bash
pytest tests/unit/test_contracts.py
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P0-D** · التوقيع والمفاتيح (SEC-2)
- **P0-F** · البيانات الأساسية للبنك (AI-1)
- **P0-G** · عينة الأحداث اليدوية (AI-2)
- **P0-H** · واجهة النموذج والنسخة الوهمية (AI-3)

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
