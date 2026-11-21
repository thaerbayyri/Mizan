# P3-E · بيانات هجمات السيناريوهين 6 و9

| | |
| --- | --- |
| **العضو المسؤول** | AI-1 |
| **المرحلة** | 3: دمج الذكاء الاصطناعي (22 تشرين الثاني، 14:00 إلى 23:00) |
| **البوابة التي تخدمها** | G3 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `ai1/scenario-data` |
| **يعتمد على** | P1-F |

---

## 1. قبل أن تبدأ

- [ ] **P1-F** · مولّد الأيام المحاكاة ⚠️ موعد صارم الليلة (AI-1) مدمجة في `main`. الملف: `phase1/P1-F_AI-1_offline-generator.md`
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b ai1/scenario-data
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P3-E: بيانات هجمات السيناريوهين 6 و9`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (AI-1, files you own: simulator/attacks/scenarios.py, tests/unit/test_scenario_generators.py):

Implement generators used by both offline evaluation and live integration tests:
- smurfing(seed, n_accounts=300, amount_range=(800,1500), minutes=3) -> list of payment specs
  each with a FULL valid approval chain (this attack has valid approvals; only volume is abnormal).
- collusion(seed, n=5) -> payments by a maker/checker pair never seen together in data/seed,
  at 02:30 Asia/Amman, to new beneficiaries, amounts 30,000–45,000 (under dual approval).
- For each: an offline mode returning Events (for evaluate.py) and a live mode that drives the
  real bank services (create/approve/check-limits/submit) with asyncio + httpx.
- grant_permission / change_limit request builders for scenario 08.

Tests: chains valid per state machine rules; collusion pair is not in maker_checker_pairs.json;
deterministic with seed.

Verify: pytest tests/unit/test_scenario_generators.py
```

## 4. التحقق (تشغّله أنت)

```bash
pytest tests/unit/test_scenario_generators.py
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P3-C** · التقييم واختبارات السيناريوهات 6 و9 و10 (AI-3)

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
