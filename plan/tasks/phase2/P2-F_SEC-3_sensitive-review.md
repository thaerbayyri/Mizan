# P2-F · العمليات الحساسة وقائمة المراجعة وربط قاطع الدائرة

| | |
| --- | --- |
| **العضو المسؤول** | SEC-3 |
| **المرحلة** | 2: الهجوم والحارس الحتمي (21 تشرين الثاني ليلاً حتى 22 تشرين الثاني 14:00) |
| **البوابة التي تخدمها** | G2 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `sec3/sensitive-review` |
| **يعتمد على** | P2-E |

---

## 1. قبل أن تبدأ

- [ ] **P2-E** · واجهة الحارس ومنطق القرار (SEC-4 (ثائر)) مدمجة في `main`. الملف: `phase2/P2-E_SEC-4_guard-api-decision.md`
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b sec3/sensitive-review
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P2-F: العمليات الحساسة وقائمة المراجعة وربط قاطع الدائرة`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (SEC-3, files you own: guard/sensitive_ops.py, guard/review.py, guard/api_review.py
(router mounted by api.py — ask SEC-4 to add one include_router line), tests/unit/test_sensitive_ops.py,
tests/integration/test_review.py, tests/scenarios/test_08_sensitive.py):

1. sensitive_ops.check(req, history, policy, now) -> list[reason codes]: SENSITIVE_OP,
   NEW_OP_TYPE (op_type never used by this service in history store), NEW_BENEFICIARY_LARGE,
   OFF_HOURS_LARGE (Asia/Amman business hours from policy). Pure function; history store
   interface injected (Redis set "ops_seen:<service_id>", beneficiary first_seen from Postgres).
2. review.py + api_review.py: GET /review (pending), POST /review/{id} {reviewer_id, action}.
   Reviewer must be role reviewer, not the maker and not any checker of that payment; sensitive
   items need two distinct reviewers; on approval call decision's "forward to signer" function;
   every action appended to the audit log with decision REVIEW.
3. POST /breaker/reset and GET /breaker in the same router using circuit_breaker.reset.

Tests: each sensitive rule; reviewer constraints; scenario 08 grant_permission and change_limit ->
HOLD, never ALLOW or BLOCK; approved by two reviewers -> settles.

Verify: pytest tests/unit/test_sensitive_ops.py && pytest -m integration tests/integration/test_review.py tests/scenarios/test_08_sensitive.py
```

## 4. التحقق (تشغّله أنت)

```bash
pytest tests/unit/test_sensitive_ops.py && pytest -m integration tests/integration/test_review.py tests/scenarios/test_08_sensitive.py
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P4-D** · إكمال لوحة المراقبة (AI-1)

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
