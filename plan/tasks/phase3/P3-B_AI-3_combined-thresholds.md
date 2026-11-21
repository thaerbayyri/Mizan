# P3-B · الدمج وضبط العتبة والربط بالحارس

| | |
| --- | --- |
| **العضو المسؤول** | AI-3 |
| **المرحلة** | 3: دمج الذكاء الاصطناعي (22 تشرين الثاني، 14:00 إلى 23:00) |
| **البوابة التي تخدمها** | G3 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `ai3/combined` |
| **يعتمد على** | P3-A، P2-H |

---

## 1. قبل أن تبدأ

- [ ] **P3-A** · تسليم Markov النهائي (AI-2) مدمجة في `main`. الملف: `phase3/P3-A_AI-2_markov-final.md`
- [ ] **P2-H** · تدريب Isolation Forest وملف الحدود الطبيعية (AI-3) مدمجة في `main`. الملف: `phase2/P2-H_AI-3_iforest-baselines.md`
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b ai3/combined
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P3-B: الدمج وضبط العتبة والربط بالحارس`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (AI-3, files you own: guard/anomaly/combined.py, guard/anomaly/train.py,
guard/anomaly/__init__.py, Makefile target "train" (ask SEC-4 to approve the Makefile change),
models/thresholds.json):

1. combined.py: load markov + token context + iforest + thresholds; score(req, history) ->
   AnomalyResult with score = max(markov_pct, iforest_pct), is_anomalous if either exceeds its own
   threshold, top_factors merged (max 3, deduplicated), model="combined". Feeds the live feature
   window via features.record_event for each authorize call.
2. train.py: one entry point running offline_generator (if data missing) -> train_markov ->
   train_iforest -> baselines -> threshold calibration on day_13 so that the share of PAYMENTS
   held because of the model is ≤ 0.4%. Write models/thresholds.json
   {"markov": t1, "iforest": t2, "calibrated_on": "day_13", "target_hold_rate": 0.004,
   "achieved_hold_rate": x}.
3. Make ANOMALY_BACKEND=combined the default in docker-compose for the guard, with the models
   directory mounted read-only. Keep the stub fallback behavior.
4. Run the full guard with normal_day.py for 5 minutes and confirm /authorize p95 latency is
   still < 50 ms; if not, profile and optimize (cache feature windows, avoid pandas in the hot path).

Verify: make train && ANOMALY_BACKEND=combined make up && python simulator/normal_day.py --rate 10 --duration 300
        check GET /health shows model loaded and not degraded
```

## 4. التحقق (تشغّله أنت)

```bash
make train && ANOMALY_BACKEND=combined make up && python simulator/normal_day.py --rate 10 --duration 300
        check GET /health shows model loaded and not degraded
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P3-C** · التقييم واختبارات السيناريوهات 6 و9 و10 (AI-3)
- **P3-F** · مراجعة الدمج (SEC-4 (ثائر))

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
