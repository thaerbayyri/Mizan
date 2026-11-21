# P3-D · الحدود الديناميكية للقاطع والسيناريو 7

| | |
| --- | --- |
| **العضو المسؤول** | SEC-3 |
| **المرحلة** | 3: دمج الذكاء الاصطناعي (22 تشرين الثاني، 14:00 إلى 23:00) |
| **البوابة التي تخدمها** | G3 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `sec3/dynamic-breaker` |
| **يعتمد على** | P2-H (`baselines.json`) |

---

## 1. قبل أن تبدأ

- [ ] **P2-H** · تدريب Isolation Forest وملف الحدود الطبيعية (AI-3) مدمجة في `main`. الملف: `phase2/P2-H_AI-3_iforest-baselines.md`
- [ ] ملاحظة: P2-H (`baselines.json`)
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b sec3/dynamic-breaker
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P3-D: الحدود الديناميكية للقاطع والسيناريو 7`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (SEC-3, files you own: guard/circuit_breaker.py, tests/unit/test_circuit_breaker.py,
tests/scenarios/test_07_multichannel.py):

1. Implement a BaselineThresholds provider reading guard/anomaly/models/baselines.json:
   threshold = min(static cap from policy, mean + k*std for the current Amman hour), k from
   policy dynamic_k_std; fall back to static when the hour is missing or the file is absent.
   Support GUARD_HOUR_OVERRIDE for the live demo.
2. Make the multi-channel rule use dynamic thresholds per channel.
3. Expose breaker state for the dashboard: GET /breaker returns level per channel + global,
   tripped_at, reasons.
4. Scenario 07 (integration): the attack replay on swift+rtgs+cliq through an APPROVED source
   (bypass provenance by using a pinned test image so we test the breaker alone) ->
   GLOBAL_FROZEN within ≤ 5 s of the first breach; all further requests FREEZE; reset needs two
   operators.

Verify: pytest tests/unit/test_circuit_breaker.py && pytest -m "integration and scenario" -k 07
```

## 4. التحقق (تشغّله أنت)

```bash
pytest tests/unit/test_circuit_breaker.py && pytest -m "integration and scenario" -k 07
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P3-F** · مراجعة الدمج (SEC-4 (ثائر))
- **P4-D** · إكمال لوحة المراقبة (AI-1)

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
