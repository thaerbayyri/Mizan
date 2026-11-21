# P1-C · بوابة التوقيع بالوضع القديم

| | |
| --- | --- |
| **العضو المسؤول** | SEC-1 |
| **المرحلة** | 1: البنك الوهمي والبيانات (21 تشرين الثاني، 12:00 إلى 22:00) |
| **البوابة التي تخدمها** | G1 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `sec1/signer-legacy` |
| **يعتمد على** | P0-C، P0-D، P0-E |

---

## 1. قبل أن تبدأ

- [ ] **P0-C** · الشهادات المحلية (SEC-1) مدمجة في `main`. الملف: `phase0/P0-C_SEC-1_certs.md`
- [ ] **P0-D** · التوقيع والمفاتيح (SEC-2) مدمجة في `main`. الملف: `phase0/P0-D_SEC-2_signing-keys.md`
- [ ] **P0-E** · مخطط قاعدة البيانات (SEC-3) مدمجة في `main`. الملف: `phase0/P0-E_SEC-3_db-schema.md`
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b sec1/signer-legacy
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P1-C: بوابة التوقيع بالوضع القديم`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (SEC-1, files you own: bank/signer_gateway.py, tests/integration/test_signer_legacy.py,
docker-compose.yml entry for signer_gateway only):

Implement signer_gateway per docs/SPEC.md §5.2 in SIGNER_MODE=legacy only (guarded mode comes in
phase 2, but structure the code so a mode check is a single function `authorize_caller(request)`).
- POST /sign {payment_id, account_id, beneficiary_id, amount_jod, channel, op_type}
- legacy: accept any caller (this models today's bank).
- On sign: emit SIGNED (signed with signer_gateway key), in ONE DB transaction debit the account
  balance and insert into ledger (payment_id unique -> second sign of same payment fails with 409),
  then emit SETTLED.
- GET /stats -> totals settled, and total settled to beneficiaries with is_attacker=true
  ("loss_jod"). This is what the dashboard and baseline script read.
- Listen plain HTTP for now on bank_net; mTLS via nginx is added in phase 2.

Integration test: sign a payment -> ledger row, balance decreased, SIGNED and SETTLED events
exist; signing the same payment twice -> 409; /stats loss counts only attacker beneficiaries.

Verify: pytest -m integration tests/integration/test_signer_legacy.py
```

## 4. التحقق (تشغّله أنت)

```bash
pytest -m integration tests/integration/test_signer_legacy.py
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P2-J** · هيكل لوحة المراقبة (AI-1)

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
