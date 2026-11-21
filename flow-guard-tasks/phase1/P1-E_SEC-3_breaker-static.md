# P1-E · قاطع الدائرة بالحدود الثابتة

| | |
| --- | --- |
| **العضو المسؤول** | SEC-3 |
| **المرحلة** | 1: البنك الوهمي والبيانات (21 تشرين الثاني، 12:00 إلى 22:00) |
| **البوابة التي تخدمها** | G1 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `sec3/breaker` |
| **يعتمد على** | G0 |

---

## 1. قبل أن تبدأ

- [ ] **البوابة G0** متحققة ومسجلة في `docs/GATES.md`. شروطها في `docs/BUILD_SEQUENCE.md`.
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b sec3/breaker
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P1-E: قاطع الدائرة بالحدود الثابتة`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (SEC-3, files you own: guard/circuit_breaker.py, tests/unit/test_circuit_breaker.py):

Implement the circuit breaker from docs/SPEC.md §5.5 with STATIC limits only (dynamic baselines
arrive in phase 3 — design a `Thresholds` provider interface so baselines can be plugged in later).
- Sliding windows 60 s and 600 s per account, per channel, global; sum and count; Redis ZSET with
  score = epoch ms, member = "<payment_id>:<amount>"; trim old members on each call; use a
  Lua script or MULTI pipeline so check+record is atomic.
- Injectable clock (callable returning epoch ms) for tests.
- check_and_record(req) -> Trip(level, reason_codes, metrics) where level ∈ NORMAL, HOLD_NEW,
  CHANNEL_FROZEN, GLOBAL_FROZEN. Escalation: first breach of a channel limit -> HOLD_NEW for that
  channel; a second breach within 10 minutes -> CHANNEL_FROZEN; >= channels_simultaneous_alert
  channels breaching in the same 60 s -> GLOBAL_FROZEN with MULTI_CHANNEL_OUTFLOW.
- Frozen state persists in Redis (key breaker:state) until reset.
- reset(operator_id): two distinct operator ids within 10 minutes are required; the first call
  returns "pending", the second resets. Same operator twice -> rejected.
- Pure function `evaluate_windows(metrics, thresholds) -> level, reasons` separated from Redis IO.

Tests with fakeredis and fake clock: window expiry, per-account limit, escalation ladder,
3-channel global freeze, reset requires two people, frozen channel blocks only that channel.

Verify: pytest tests/unit/test_circuit_breaker.py
```

## 4. التحقق (تشغّله أنت)

```bash
pytest tests/unit/test_circuit_breaker.py
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P2-E** · واجهة الحارس ومنطق القرار (SEC-4 (ثائر))

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
