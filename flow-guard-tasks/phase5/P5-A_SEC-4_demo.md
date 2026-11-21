# P5-A · نص العرض وأمر `make demo`

| | |
| --- | --- |
| **العضو المسؤول** | SEC-4 (ثائر) |
| **المرحلة** | 5: العرض (24 تشرين الثاني) |
| **البوابة التي تخدمها** | — (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `sec4/demo` |
| **يعتمد على** | G4 |

---

## 1. قبل أن تبدأ

- [ ] **البوابة G4** متحققة ومسجلة في `docs/GATES.md`. شروطها في `docs/BUILD_SEQUENCE.md`.
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b sec4/demo
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P5-A: نص العرض وأمر `make demo``. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (SEC-4, files you own: scripts/demo.py, docs/DEMO.md, Makefile target demo):

1. scripts/demo.py: an interactive, step-by-step runner for the 3-minute live demo; each step waits
   for Enter and prints in Arabic what the presenter should say:
   step 1: reset state (clean ledger/audit/breaker), start normal traffic, open dashboard;
   step 2: legacy mode, launch the Binance replay for 45 s — loss counter climbs;
   step 3: stop, switch to guarded mode, relaunch the identical replay — first request BLOCK
           with «مصدر غير معتمد», then multi-channel FREEZE, loss stays ~0;
   step 4: show audit chain verify OK, then show the scenario/metrics table from results/metrics.md.
   Each step must be idempotent and finish in < 10 s of setup time. Ctrl-C safely stops everything.
2. docs/DEMO.md: the exact script (who speaks, what to click, what number appears), timings,
   recovery steps if something fails (switch to backup video at docs/demo.mp4),
   and the expected judge questions with answers from docs/SPEC.md.

Verify: run make demo end to end twice, timing each step.
```

## 4. التحقق (تشغّله أنت)

```bash
run make demo end to end twice, timing each step.
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P5-B** · تجهيز تسجيل الفيديو الاحتياطي (AI-1)

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
