# P2-D · بوابة التوقيع بالوضع المحمي

| | |
| --- | --- |
| **العضو المسؤول** | SEC-1 |
| **المرحلة** | 2: الهجوم والحارس الحتمي (21 تشرين الثاني ليلاً حتى 22 تشرين الثاني 14:00) |
| **البوابة التي تخدمها** | G2 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `sec1/signer-guarded` |
| **يعتمد على** | P2-C، P0-D، وتصريح التوقيع من P2-E |

---

## 1. قبل أن تبدأ

- [ ] **P2-C** · mTLS وإثبات المصدر (SEC-1) مدمجة في `main`. الملف: `phase2/P2-C_SEC-1_mtls-provenance.md`
- [ ] **P0-D** · التوقيع والمفاتيح (SEC-2) مدمجة في `main`. الملف: `phase0/P0-D_SEC-2_signing-keys.md`
- [ ] **P2-E** · واجهة الحارس ومنطق القرار (SEC-4 (ثائر)) مدمجة في `main`. الملف: `phase2/P2-E_SEC-4_guard-api-decision.md`
- [ ] ملاحظة: P2-C، P0-D، وتصريح التوقيع من P2-E
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b sec1/signer-guarded
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P2-D: بوابة التوقيع بالوضع المحمي`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (SEC-1, files you own: bank/signer_gateway.py, tests/integration/test_signer_guarded.py,
tests/scenarios/test_11_fail_closed.py):

Add SIGNER_MODE=guarded to signer_gateway per docs/SPEC.md §5.2:
- authorize_caller(request): require header X-Client-CN == "guard" (set by signer_nginx) AND a
  header X-Guard-Token containing a token verifiable with the guard public key from
  infra/keys/registry.json (bank/common/signing.verify_token). Token fields must match the request
  body (payment_id, amount_jod, channel) and decision == "ALLOW"; exp <= 30 s; nonce stored in
  Redis SET NX with 60 s TTL to block replay.
- Any failure -> 403 with a reason code, and log it.
- signer only reachable through signer_nginx.

Tests: valid token signs; wrong CN, missing token, expired token, replayed nonce, amount mismatch
-> 403. Scenario 11: stop the guard container, run payments submit and the attack replay ->
zero new ledger rows.

Verify: pytest -m integration tests/integration/test_signer_guarded.py tests/scenarios/test_11_fail_closed.py
```

## 4. التحقق (تشغّله أنت)

```bash
pytest -m integration tests/integration/test_signer_guarded.py tests/scenarios/test_11_fail_closed.py
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- لا توجد مهمة تنتظر هذه المهمة مباشرة. أبلغ القائد SEC-4 عند الدمج.

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
