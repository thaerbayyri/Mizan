# P2-H · تدريب Isolation Forest وملف الحدود الطبيعية

| | |
| --- | --- |
| **العضو المسؤول** | AI-3 |
| **المرحلة** | 2: الهجوم والحارس الحتمي (21 تشرين الثاني ليلاً حتى 22 تشرين الثاني 14:00) |
| **البوابة التي تخدمها** | G2 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `ai3/iforest-real` |
| **يعتمد على** | P1-F (بيانات المحاكاة) |

---

## 1. قبل أن تبدأ

- [ ] **P1-F** · مولّد الأيام المحاكاة ⚠️ موعد صارم الليلة (AI-1) مدمجة في `main`. الملف: `phase1/P1-F_AI-1_offline-generator.md`
- [ ] ملاحظة: P1-F (بيانات المحاكاة)
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b ai3/iforest-real
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P2-H: تدريب Isolation Forest وملف الحدود الطبيعية`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (AI-3, files you own: guard/anomaly/iforest.py, guard/anomaly/baselines.py,
guard/anomaly/train_iforest.py, tests/unit/test_baselines.py):

1. train_iforest.py --data data/sim --train 1-12 --out guard/anomaly/models: per-minute features
   per service from days 1–12, fit IForestModel, save models/iforest.joblib and the training
   p99 per feature (for top_factors).
2. baselines.py: compute baselines.json exactly per the JSON Schema in docs/CONTRACTS.md from
   days 1–12: per channel and global, per Amman hour 0–23, 60 s windows: count_mean, count_std,
   sum_mean, sum_std (business days only; include zero-activity minutes in the statistics).
   Validate the output against the schema before writing guard/anomaly/models/baselines.json.
3. Notify SEC-3 (in your summary) when baselines.json is ready, with the path and an example
   threshold for swift at 10:00 = sum_mean + 4*sum_std.

Tests: schema validation; zero-activity hours handled; baselines deterministic.

Verify: python guard/anomaly/train_iforest.py --data data/sim && python -m guard.anomaly.baselines --data data/sim
        pytest tests/unit/test_baselines.py
```

## 4. التحقق (تشغّله أنت)

```bash
python guard/anomaly/train_iforest.py --data data/sim && python -m guard.anomaly.baselines --data data/sim
        pytest tests/unit/test_baselines.py
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P3-B** · الدمج وضبط العتبة والربط بالحارس (AI-3)
- **P3-D** · الحدود الديناميكية للقاطع والسيناريو 7 (SEC-3)

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
