# P3-F · مراجعة الدمج

| | |
| --- | --- |
| **العضو المسؤول** | SEC-4 (ثائر) |
| **المرحلة** | 3: دمج الذكاء الاصطناعي (22 تشرين الثاني، 14:00 إلى 23:00) |
| **البوابة التي تخدمها** | G3 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `sec4/integration` |
| **يعتمد على** | P3-B، P3-D |

---

## 1. قبل أن تبدأ

- [ ] **P3-B** · الدمج وضبط العتبة والربط بالحارس (AI-3) مدمجة في `main`. الملف: `phase3/P3-B_AI-3_combined-thresholds.md`
- [ ] **P3-D** · الحدود الديناميكية للقاطع والسيناريو 7 (SEC-3) مدمجة في `main`. الملف: `phase3/P3-D_SEC-3_breaker-dynamic.md`
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b sec4/integration
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P3-F: مراجعة الدمج`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (SEC-4, review + glue only; files you own: guard/decision.py, guard/api.py, Makefile,
docker-compose.yml):

1. Review the diff of guard/anomaly/ and guard/circuit_breaker.py merged today against
   docs/SPEC.md §5.5, §5.7, §5.8 and docs/CONTRACTS.md. Report deviations as a checklist.
2. Ensure decision.py passes the right `history` to anomaly.score and calls
   features.record_event; ensure the model can only ADD reasons (never BLOCK).
3. Run the whole test suite: make test && make test-int. Fix glue issues in your files; for bugs in
   other owners' files, write precise issue descriptions (file, function, failing test, expected).
4. Confirm gate G3 from docs/BUILD_SEQUENCE.md and write the result to docs/GATES.md
   (date, gate, each criterion PASS/FAIL with the command used).

Verify: make test && make test-int
```

## 4. التحقق (تشغّله أنت)

```bash
make test && make test-int
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- لا توجد مهمة تنتظر هذه المهمة مباشرة. أبلغ القائد SEC-4 عند الدمج.

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
