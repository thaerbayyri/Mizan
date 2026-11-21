# P2-E · واجهة الحارس ومنطق القرار

| | |
| --- | --- |
| **العضو المسؤول** | SEC-4 (ثائر) |
| **المرحلة** | 2: الهجوم والحارس الحتمي (21 تشرين الثاني ليلاً حتى 22 تشرين الثاني 14:00) |
| **البوابة التي تخدمها** | G2 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `sec4/guard-api` |
| **يعتمد على** | P2-B، و`provenance.py` من P2-C، وP1-D، وP1-E، وP0-H |

---

## 1. قبل أن تبدأ

- [ ] **P2-B** · السياسات وآلة الحالات ومنع التكرار (SEC-2) مدمجة في `main`. الملف: `phase2/P2-B_SEC-2_state-machine.md`
- [ ] **P2-C** · mTLS وإثبات المصدر (SEC-1) مدمجة في `main`. الملف: `phase2/P2-C_SEC-1_mtls-provenance.md`
- [ ] **P1-D** · سجل التدقيق المتسلسل (SEC-3) مدمجة في `main`. الملف: `phase1/P1-D_SEC-3_audit-log.md`
- [ ] **P1-E** · قاطع الدائرة بالحدود الثابتة (SEC-3) مدمجة في `main`. الملف: `phase1/P1-E_SEC-3_breaker-static.md`
- [ ] **P0-H** · واجهة النموذج والنسخة الوهمية (AI-3) مدمجة في `main`. الملف: `phase0/P0-H_AI-3_anomaly-interface.md`
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b sec4/guard-api
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P2-E: واجهة الحارس ومنطق القرار`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (SEC-4, files you own: guard/api.py, guard/decision.py, guard/reasons.py, guard/token.py,
guard/Dockerfile, docker-compose.yml entry for guard, tests/unit/test_decision.py,
tests/unit/test_reasons.py, tests/integration/test_guard_flow.py):

1. guard/decision.py: authorize(req, ctx, deps) exactly in the order of docs/SPEC.md §5.8:
   provenance -> state machine -> idempotency -> circuit breaker -> sensitive ops (call
   deps.sensitive_ops.check if available, else no-op) -> anomaly.score. Decisions ALLOW, HOLD,
   BLOCK, FREEZE. Wrap the whole thing so any exception -> BLOCK with GUARD_ERROR. Always call
   audit_log.append BEFORE returning. Measure latency_ms.
   On ALLOW: emit SIGN_REQUESTED (signed with the guard key), mint the signer token
   (guard/token.py), call signer via signer_nginx with the guard client cert, return its result.
   On HOLD: insert into review_queue.
2. guard/api.py: FastAPI app. POST /authorize (reads X-Client-CN and X-Real-IP set by nginx;
   rejects if absent), GET /health (redis, postgres, policy loaded, model state from
   guard.anomaly.MODEL_DEGRADED), GET /decisions?since= for the dashboard.
   Startup: load_policy (refuse to start on error), load registry and lock file.
3. guard/reasons.py: every reason code from docs/CONTRACTS.md with Arabic and English text, and
   a helper to(codes) -> (ar_list, en_list). Test that every code used anywhere in guard/ exists here.
4. Dockerfile: non-root user, no signing keys of the bank mounted, only the guard key/cert.

Tests: unit tests for decision ordering with fakes (e.g. untrusted source short-circuits before
state machine; exception -> BLOCK; audit written for every outcome). Integration: normal payment
through the guard in guarded mode settles; payment without approval -> BLOCK with Arabic reason.

Verify: pytest tests/unit/test_decision.py tests/unit/test_reasons.py
        SIGNER_MODE=guarded make up && pytest -m integration tests/integration/test_guard_flow.py
        make guarded  (replay must be blocked on the first request)
```

## 4. التحقق (تشغّله أنت)

```bash
pytest tests/unit/test_decision.py tests/unit/test_reasons.py
        SIGNER_MODE=guarded make up && pytest -m integration tests/integration/test_guard_flow.py
        make guarded  (replay must be blocked on the first request)
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P2-D** · بوابة التوقيع بالوضع المحمي (SEC-1)
- **P2-F** · العمليات الحساسة وقائمة المراجعة وربط قاطع الدائرة (SEC-3)
- **P2-J** · هيكل لوحة المراقبة (AI-1)

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
