# P3-A · تسليم Markov النهائي

| | |
| --- | --- |
| **العضو المسؤول** | AI-2 |
| **المرحلة** | 3: دمج الذكاء الاصطناعي (22 تشرين الثاني، 14:00 إلى 23:00) |
| **البوابة التي تخدمها** | G3 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `ai2/markov-final` |
| **يعتمد على** | P2-G |

---

## 1. قبل أن تبدأ

- [ ] **P2-G** · تدريب Markov على البيانات الحقيقية (AI-2) مدمجة في `main`. الملف: `phase2/P2-G_AI-2_markov-real.md`
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b ai2/markov-final
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P3-A: تسليم Markov النهائي`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (AI-2, files you own: guard/anomaly/markov.py, guard/anomaly/tokens.py,
tests/scenarios/test_09_collusion.py (shared with AI-3: you write the Markov-level assertions)):

Finalize the Markov model for integration:
1. Provide a function markov_score_for_request(req, history, ctx) -> (score, factors) that builds
   the chain from history (events of this payment) and scores it. This is what combined.py calls.
2. Freeze the token vocabulary and Arabic factor dictionary; add any missing translations so no
   factor ever falls back to raw tokens (test this over all day_13 chains).
3. Write the Markov part of scenario 09: two employees who never worked together, valid approvals
   at 02:30 Amman time to new beneficiaries — Markov score must exceed the calibrated threshold
   for all 5 payments.
4. Load time of the model < 1 s; score < 2 ms p95 (add a benchmark test).

Verify: pytest tests/unit/test_markov.py tests/scenarios/test_09_collusion.py -m "not integration"
```

## 4. التحقق (تشغّله أنت)

```bash
pytest tests/unit/test_markov.py tests/scenarios/test_09_collusion.py -m "not integration"
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P3-B** · الدمج وضبط العتبة والربط بالحارس (AI-3)

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
