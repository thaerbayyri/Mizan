# P2-B · السياسات وآلة الحالات ومنع التكرار

| | |
| --- | --- |
| **العضو المسؤول** | SEC-2 |
| **المرحلة** | 2: الهجوم والحارس الحتمي (21 تشرين الثاني ليلاً حتى 22 تشرين الثاني 14:00) |
| **البوابة التي تخدمها** | G2 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `sec2/state-machine` |
| **يعتمد على** | P0-D (يمكن البدء من المرحلة 1) |

---

## 1. قبل أن تبدأ

- [ ] **P0-D** · التوقيع والمفاتيح (SEC-2) مدمجة في `main`. الملف: `phase0/P0-D_SEC-2_signing-keys.md`
- [ ] ملاحظة: P0-D (يمكن البدء من المرحلة 1)
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b sec2/state-machine
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P2-B: السياسات وآلة الحالات ومنع التكرار`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (SEC-2, files you own: guard/policies.py, guard/state_machine.py, guard/idempotency.py,
tests/unit/test_policies.py, tests/unit/test_state_machine.py, tests/scenarios/test_02_*.py ..
test_05_*.py):

1. guard/policies.py: pydantic v2 models for guard/policies.yaml (SPEC §5.10) with validation:
   states unique and ordered, every emitter is a known service, numeric limits > 0, business hours
   parse. load_policy(path) raises PolicyError on any problem (the guard must refuse to start).
2. guard/state_machine.py: evaluate(events, request, policy, registry, now) -> Result(ok, reasons)
   as a pure function implementing every rule in docs/SPEC.md §5.4 and docs/TEAM_TASKS.md SEC-2:
   BAD_EVENT_SIGNATURE, UNAUTHORIZED_EMITTER, INCOMPLETE_CHAIN (missing, skipped, reordered,
   duplicated states, or extra states after LIMIT_CHECKED), MAKER_IS_CHECKER,
   DUAL_APPROVAL_MISSING, STEP_TIMEOUT (per-step and limit-to-sign), CHAIN_MISMATCH (amount,
   channel, beneficiary, account, op_type across all events and vs the request).
   Collect ALL failing reasons, not only the first. Must run < 5 ms for 7 events.
3. guard/idempotency.py: claim(payment_id, redis) -> bool using SET NX EX 86400.
4. Unit tests: at least one pass and one fail case per rule; property-style test that any
   permutation of a valid chain other than the correct order fails.
5. Scenario tests (marker scenario) calling state_machine directly with signed events:
   02 no approval -> fail INCOMPLETE_CHAIN; 03 maker approves own -> MAKER_IS_CHECKER;
   04 APPROVED signed with limits_svc key or tampered -> BAD_EVENT_SIGNATURE / UNAUTHORIZED_EMITTER;
   05 claim twice -> second False.
List any new reason codes for guard/reasons.py in your summary.

Verify: pytest tests/unit/test_policies.py tests/unit/test_state_machine.py -m "not integration"
        pytest -m scenario -k "02 or 03 or 04 or 05"
```

## 4. التحقق (تشغّله أنت)

```bash
pytest tests/unit/test_policies.py tests/unit/test_state_machine.py -m "not integration"
        pytest -m scenario -k "02 or 03 or 04 or 05"
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P2-E** · واجهة الحارس ومنطق القرار (SEC-4 (ثائر))

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
