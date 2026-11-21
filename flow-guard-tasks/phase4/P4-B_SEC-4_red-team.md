# P4-B · محاولات كسر الحارس

| | |
| --- | --- |
| **العضو المسؤول** | SEC-4 (ثائر) |
| **المرحلة** | 4: التحقق الكامل والأرقام (23 تشرين الثاني) |
| **البوابة التي تخدمها** | G4 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `sec4/red-team` |
| **يعتمد على** | G3 |

---

## 1. قبل أن تبدأ

- [ ] **البوابة G3** متحققة ومسجلة في `docs/GATES.md`. شروطها في `docs/BUILD_SEQUENCE.md`.
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b sec4/red-team
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P4-B: محاولات كسر الحارس`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (SEC-4, files you own: tests/redteam/*.py, docs/RED_TEAM.md):

Write one automated test per attack attempt against the running stack, then document results in
docs/RED_TEAM.md (attempt | expected | result | fix/owner):
1. Call guard:8000 directly from bank_net bypassing nginx with a forged X-Client-CN header
   (must be unreachable — network isolation).
2. Send X-Client-CN through nginx without a client cert (nginx must reject) and with a cert from
   a different self-made CA.
3. Replay a captured guard->signer token; use an expired token; modify amount after signing.
4. Event signed by limits_svc claiming type APPROVED; event with valid signature but altered
   payment_id.
5. Split a 600,000 JOD transfer into 600 × 1,000 JOD with valid approvals.
6. Hammer /authorize while restarting the guard container: no ALLOW may be issued without an
   audit row; signer must reject during downtime.
7. Try to edit guard/policies.yaml inside the running container (read-only filesystem expected).
For any successful bypass, open an issue for the owner with reproduction steps.

Verify: pytest tests/redteam -m integration
```

## 4. التحقق (تشغّله أنت)

```bash
pytest tests/redteam -m integration
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- لا توجد مهمة تنتظر هذه المهمة مباشرة. أبلغ القائد SEC-4 عند الدمج.

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
