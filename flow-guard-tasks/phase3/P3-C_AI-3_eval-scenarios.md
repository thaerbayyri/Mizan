# P3-C · التقييم واختبارات السيناريوهات 6 و9 و10

| | |
| --- | --- |
| **العضو المسؤول** | AI-3 |
| **المرحلة** | 3: دمج الذكاء الاصطناعي (22 تشرين الثاني، 14:00 إلى 23:00) |
| **البوابة التي تخدمها** | G3 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `ai3/eval` |
| **يعتمد على** | P3-B، P3-E |

---

## 1. قبل أن تبدأ

- [ ] **P3-B** · الدمج وضبط العتبة والربط بالحارس (AI-3) مدمجة في `main`. الملف: `phase3/P3-B_AI-3_combined-thresholds.md`
- [ ] **P3-E** · بيانات هجمات السيناريوهين 6 و9 (AI-1) مدمجة في `main`. الملف: `phase3/P3-E_AI-1_scenario-data.md`
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b ai3/eval
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P3-C: التقييم واختبارات السيناريوهات 6 و9 و10`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (AI-3, files you own: guard/anomaly/evaluate.py, results/ai_eval.md,
tests/scenarios/test_06_smurfing.py, tests/scenarios/test_09_collusion.py (integration part),
tests/scenarios/test_10_normal_day.py):

1. evaluate.py writes results/ai_eval.md: false-positive rate on held-out day_14 (payments held
   because of the model / total), detection for scenario 6 and 9 data from simulator/attacks/
   scenarios.py, score distributions (PNG to docs/figures/), model latency p50/p95.
   Every number must be computed by the script — nothing typed manually.
2. Scenario 06 (integration): smurfing burst through the real guard -> HOLD within the first
   60 s and FREEZE afterwards (breaker + model).
3. Scenario 09 (integration): collusion payments through the real guard -> HOLD with
   UNUSUAL_SEQUENCE and an Arabic factor.
4. Scenario 10: replay day_14 through the decision logic (direct call with real models, breaker
   with fakeredis and simulated clock) -> holds < 0.5% and zero BLOCK/FREEZE.

Verify: python -m guard.anomaly.evaluate && pytest -m scenario -k "06 or 09 or 10"
```

## 4. التحقق (تشغّله أنت)

```bash
python -m guard.anomaly.evaluate && pytest -m scenario -k "06 or 09 or 10"
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- لا توجد مهمة تنتظر هذه المهمة مباشرة. أبلغ القائد SEC-4 عند الدمج.

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
