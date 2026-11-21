# P0-F · البيانات الأساسية للبنك

| | |
| --- | --- |
| **العضو المسؤول** | AI-1 |
| **المرحلة** | 0: الأساس المشترك (21 تشرين الثاني، 08:30 إلى 12:00) |
| **البوابة التي تخدمها** | G0 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `ai1/seed` |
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
git checkout -b ai1/seed
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P0-F: البيانات الأساسية للبنك`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (AI-1, files you own: simulator/seed_data.py, simulator/common.py, tests/unit/test_seed.py):

simulator/seed_data.py --seed 42 --out data/seed [--load-db]
Generates deterministic master data:
- 2,000 accounts (70% individual, 30% company), daily limits: individual 5,000–20,000 JOD,
  company 50,000–2,000,000 JOD, opening balances 10–50x the daily limit.
- 5,000 beneficiaries with valid-format Jordanian IBANs (JO + 2 digits + 4 uppercase letters +
  22 digits), first_seen spread over the last 2 years; plus 20 beneficiaries with is_attacker=true.
- 60 employees: 30 makers, 25 checkers, 5 reviewers, plus 2 operators. Each maker gets 2–3 usual
  checkers — store this in data/seed/maker_checker_pairs.json; this relationship matters for the
  collusion scenario.
Writes JSON files to data/seed/ and, with --load-db, inserts into Postgres tables from
infra/sql/init.sql (use DATABASE_URL env).

simulator/common.py: shared helpers (seeded RNG factory, IBAN generator, Amman timezone helpers,
business-hours check Sun–Thu 08:00–16:00 Asia/Amman).

Tests: determinism (same seed -> identical files), IBAN regex, counts, every maker has 2–3 checkers
and never is their own checker.

Verify: python simulator/seed_data.py --seed 42 --out data/seed && pytest tests/unit/test_seed.py
```

## 4. التحقق (تشغّله أنت)

```bash
python simulator/seed_data.py --seed 42 --out data/seed && pytest tests/unit/test_seed.py
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P1-F** · مولّد الأيام المحاكاة ⚠️ موعد صارم الليلة (AI-1)

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
