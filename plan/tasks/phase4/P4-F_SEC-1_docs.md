# P4-F · التوثيق

| | |
| --- | --- |
| **العضو المسؤول** | SEC-1 وSEC-2 |
| **المرحلة** | 4: التحقق الكامل والأرقام (23 تشرين الثاني) |
| **البوابة التي تخدمها** | G4 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `sec1/docs` أو `sec2/docs` |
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
git checkout -b sec1/docs`
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P4-F: التوثيق`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (SEC-1 writes docs/ARCHITECTURE.md and the provenance/mTLS parts of docs/DECISIONS.md;
SEC-2 writes the state machine, signing and policy parts of docs/DECISIONS.md and the
"How to change policy" section of README.md):

- docs/ARCHITECTURE.md: Mermaid diagram of services, networks (bank_net, guard_internal), nginx,
  docker-proxy, guard, signer; the red attack path of the rogue container; a sequence diagram of a
  normal payment and of the blocked attack; trust boundaries; what is fail-closed and why.
- docs/DECISIONS.md: one entry per decision (context, decision, alternatives, consequences):
  attestor-based image check instead of self-reported digest; nginx mTLS termination; Redis Streams
  instead of Kafka; model can only HOLD; canonical JSON; per-payment streams.
- README "How to change policy": edit guard/policies.yaml, restart guard, two-person rule,
  examples (raise SWIFT limit, add a sensitive op).
- README "Limitations" from docs/SPEC.md §11.
Keep Arabic first, then English.

Verify: render Mermaid locally (mermaid-cli if installed) or check on GitHub preview.
```

## 4. التحقق (تشغّله أنت)

```bash
render Mermaid locally (mermaid-cli if installed) or check on GitHub preview.
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- لا توجد مهمة تنتظر هذه المهمة مباشرة. أبلغ القائد SEC-4 عند الدمج.

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
