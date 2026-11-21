# P0-C · الشهادات المحلية

| | |
| --- | --- |
| **العضو المسؤول** | SEC-1 |
| **المرحلة** | 0: الأساس المشترك (21 تشرين الثاني، 08:30 إلى 12:00) |
| **البوابة التي تخدمها** | G0 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `sec1/certs` |
| **يعتمد على** | P0-A |

---

## 1. قبل أن تبدأ

- [ ] **P0-A** · هيكل المستودع (M0) (SEC-4 (ثائر)) مدمجة في `main`. الملف: `phase0/P0-A_SEC-4_repo-skeleton.md`
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b sec1/certs
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P0-C: الشهادات المحلية`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (SEC-1, files you own: infra/certs/gen_certs.sh, infra/certs/README.md,
tests/unit/test_certs.py):

Write an idempotent bash script infra/certs/gen_certs.sh that, using only OpenSSL:
1. Creates a local CA (EC P-256, 825 days) at infra/secrets/certs/ca.{key,crt}
   if it does not exist.
2. For each service id: payments_svc approvals_svc limits_svc payroll_svc guard signer_gateway
   guard_nginx signer_nginx dashboard — creates a key and a cert signed by the CA with
   CN=<service_id> and SAN DNS:<service_id>, DNS:localhost; extendedKeyUsage serverAuth,clientAuth.
3. Additionally creates "rogue" material by COPYING payments_svc.key/.crt into
   infra/secrets/certs/stolen/ (this simulates stolen credentials for the attack scenario —
   add a loud comment explaining this is intentional for the demo).
4. Never overwrites existing certs unless --force is given.
5. Sets file permissions 600 on keys.

infra/certs/README.md: how to run, how to inspect a cert (openssl x509 -noout -subject), and how
each container must only mount its own files.

tests/unit/test_certs.py: run the script into a temp dir (env var CERTS_DIR overrides output),
then assert each cert verifies against the CA and its CN matches.

Verify: bash infra/certs/gen_certs.sh && pytest tests/unit/test_certs.py
```

## 4. التحقق (تشغّله أنت)

```bash
bash infra/certs/gen_certs.sh && pytest tests/unit/test_certs.py
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P1-C** · بوابة التوقيع بالوضع القديم (SEC-1)
- **P2-C** · mTLS وإثبات المصدر (SEC-1)

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
