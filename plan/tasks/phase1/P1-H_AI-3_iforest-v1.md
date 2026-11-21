# P1-H · الخصائص ونسخة Isolation Forest الأولى

| | |
| --- | --- |
| **العضو المسؤول** | AI-3 |
| **المرحلة** | 1: البنك الوهمي والبيانات (21 تشرين الثاني، 12:00 إلى 22:00) |
| **البوابة التي تخدمها** | G1 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `ai3/iforest` |
| **يعتمد على** | P0-G، P0-H |

---

## 1. قبل أن تبدأ

- [ ] **P0-G** · عينة الأحداث اليدوية (AI-2) مدمجة في `main`. الملف: `phase0/P0-G_AI-2_sample-fixtures.md`
- [ ] **P0-H** · واجهة النموذج والنسخة الوهمية (AI-3) مدمجة في `main`. الملف: `phase0/P0-H_AI-3_anomaly-interface.md`
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b ai3/iforest
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P1-H: الخصائص ونسخة Isolation Forest الأولى`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (AI-3, files you own: guard/anomaly/features.py, guard/anomaly/iforest.py,
tests/unit/test_features.py, tests/unit/test_iforest.py):

1. features.py:
   - FEATURES = ordered list: count, sum_jod, mean_jod, distinct_beneficiaries, new_beneficiaries,
     new_op_types, distinct_channels, distinct_actors, hour_sin, hour_cos, is_business_day.
   - minute_features_from_events(events: Iterable[Event], ctx) -> pandas DataFrame indexed by
     (service_id, minute) — used offline on parquet.
   - live_features(service_id, now, redis) -> np.ndarray — same computation from a live Redis
     window (keep the last 60 s of events per service in a ZSET "feat:<service_id>"); provide
     record_event(event, redis) to feed it.
   - A parity test helper proving offline and live give identical vectors for the same events.
2. iforest.py: class IForestModel: fit(df), score(vector) -> (score in [0,1] where higher = more
   anomalous, top_factors in Arabic naming the 2 features most above their training p99,
   e.g. "عدد مستفيدين مختلفين أعلى بكثير من المعتاد"), save/load with joblib.
   IsolationForest(n_estimators=200, contamination="auto", random_state=42).
   Train now on tests/fixtures/sample_events.json.

Tests: offline/live parity with fakeredis; smurfing samples score above normal minutes;
determinism; score() < 3 ms.

Verify: pytest tests/unit/test_features.py tests/unit/test_iforest.py
```

## 4. التحقق (تشغّله أنت)

```bash
pytest tests/unit/test_features.py tests/unit/test_iforest.py
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- لا توجد مهمة تنتظر هذه المهمة مباشرة. أبلغ القائد SEC-4 عند الدمج.

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
