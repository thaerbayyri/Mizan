# P1-A · خدمات البنك ومسجّل الأحداث (M1)

| | |
| --- | --- |
| **العضو المسؤول** | SEC-4 (ثائر) |
| **المرحلة** | 1: البنك الوهمي والبيانات (21 تشرين الثاني، 12:00 إلى 22:00) |
| **البوابة التي تخدمها** | G1 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `sec4/bank` |
| **يعتمد على** | G0 (التوقيع P0-D، والمخطط P0-E) |

---

## 1. قبل أن تبدأ

- [ ] **P0-D** · التوقيع والمفاتيح (SEC-2) مدمجة في `main`. الملف: `phase0/P0-D_SEC-2_signing-keys.md`
- [ ] **P0-E** · مخطط قاعدة البيانات (SEC-3) مدمجة في `main`. الملف: `phase0/P0-E_SEC-3_db-schema.md`
- [ ] **البوابة G0** متحققة.
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b sec4/bank
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P1-A: خدمات البنك ومسجّل الأحداث (M1)`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (SEC-4, files you own: bank/common/{config.py,bus.py,db.py,clock.py,service_base.py},
bank/payments_svc.py, bank/approvals_svc.py, bank/limits_svc.py, bank/recorder.py, bank/Dockerfile,
docker-compose.yml (service entries), tests/integration/test_e2e_payment.py):

Implement milestone M1 from docs/SPEC.md §5.1 using signing from bank/common/signing.py and models
from bank/common/contracts.py. Do not implement payroll_svc (SEC-2) or signer_gateway (SEC-1).

- bank/common/bus.py: publish(event) -> XADD to events:{payment_id} and events:all (maxlen ~1e6);
  read_chain(payment_id) -> list[Event] via XRANGE.
- bank/common/service_base.py: FastAPI app factory that loads the service's own private key from
  /run/secrets/<svc>.pem, a /health endpoint checking redis+postgres, structured JSON logs with
  payment_id and trace_id.
- payments_svc: POST /payments {account_id, beneficiary_id, amount_jod, channel, actor_id}
  -> emits CREATED, runs validation (account exists, beneficiary exists and IBAN valid, amount > 0,
  channel in its allowed channels), emits VALIDATED or returns 422.
  POST /payments/{id}/submit -> after LIMIT_CHECKED, forwards a sign request. In SIGNER_MODE=legacy
  it calls the signer gateway directly; in guarded mode it calls the guard /authorize
  (URL from env GUARD_URL). Use httpx with mTLS client cert from /run/secrets.
- approvals_svc: POST /payments/{id}/approve {actor_id} -> emits APPROVED. It must NOT enforce
  maker/checker itself (the guard does — we want to prove the guard catches it), but must
  reject unknown actors.
- limits_svc: POST /payments/{id}/check-limits -> checks account daily limit from Postgres and
  emits LIMIT_CHECKED or returns 409.
- bank/recorder.py: consumer group on events:all that inserts events into Postgres idempotently
  (ON CONFLICT DO NOTHING).
- docker-compose: add these services on network bank_net, each mounting only its own key and
  cert, healthchecks, depends_on healthy redis/postgres.

Integration test: create -> approve (different actor) -> check-limits -> submit in legacy mode
(mock the signer with a tiny test server if the real one is not merged yet) -> chain in Redis has
CREATED, VALIDATED, APPROVED, LIMIT_CHECKED with valid signatures; recorder wrote them to Postgres.

Verify: make up && pytest -m integration tests/integration/test_e2e_payment.py
```

## 4. التحقق (تشغّله أنت)

```bash
make up && pytest -m integration tests/integration/test_e2e_payment.py
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P1-B** · خدمة الرواتب ومراجعة الأحداث (SEC-2)
- **P2-J** · هيكل لوحة المراقبة (AI-1)

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
