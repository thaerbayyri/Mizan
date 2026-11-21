# P0-D · التوقيع والمفاتيح

| | |
| --- | --- |
| **العضو المسؤول** | SEC-2 |
| **المرحلة** | 0: الأساس المشترك (21 تشرين الثاني، 08:30 إلى 12:00) |
| **البوابة التي تخدمها** | G0 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `sec2/signing` |
| **يعتمد على** | P0-B |

---

## 1. قبل أن تبدأ

- [ ] **P0-B** · ملف العقود المشتركة (SEC-4 (ثائر)) مدمجة في `main`. الملف: `phase0/P0-B_SEC-4_contracts.md`
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b sec2/signing
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P0-D: التوقيع والمفاتيح`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (SEC-2, files you own: bank/common/signing.py, bank/common/canonical.py,
infra/keys/gen_keys.py, tests/unit/test_signing.py):

1. bank/common/canonical.py: canonical_json(obj) -> bytes exactly as in docs/CONTRACTS.md.
   Decimals must be serialized as strings with 3 decimal places; reject floats for amount_jod.
2. infra/keys/gen_keys.py: generates an Ed25519 key pair per service id
   (payments_svc approvals_svc limits_svc payroll_svc guard signer_gateway) into
   infra/secrets/keys/<svc>.pem (PKCS8, mode 600) and writes public keys to
   infra/keys/registry.json as {"<svc>": "<base64 raw public key>"}. Idempotent; --force to rotate.
   Also copy payments_svc.pem to infra/secrets/keys/stolen/ (attack simulation, comment why).
3. bank/common/signing.py:
   - load_private_key(path), load_registry(path)
   - sign_event(event: Event, key) -> Event   (fills "sig" over canonical_json of event minus sig)
   - verify_event(event: Event, registry) -> bool   (False on unknown service, bad base64, bad sig;
     never raises)
   - sign_token(payload: dict, key) / verify_token(token, public_key, now) for the guard->signer
     authorization token (fields: payment_id, amount_jod, channel, decision, nonce, exp).
     Reject if exp < now.
   Use Event from bank/common/contracts.py.

Tests: round trip; changing any single field (amount, actor_id, type, ts) breaks verification;
signature by another service's key fails; unknown service fails; expired token fails;
canonical JSON is stable across dict ordering and handles Arabic text.

Verify: python infra/keys/gen_keys.py && pytest tests/unit/test_signing.py
```

## 4. التحقق (تشغّله أنت)

```bash
python infra/keys/gen_keys.py && pytest tests/unit/test_signing.py
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P1-A** · خدمات البنك ومسجّل الأحداث (M1) (SEC-4 (ثائر))
- **P1-C** · بوابة التوقيع بالوضع القديم (SEC-1)
- **P2-B** · السياسات وآلة الحالات ومنع التكرار (SEC-2)
- **P2-D** · بوابة التوقيع بالوضع المحمي (SEC-1)

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
