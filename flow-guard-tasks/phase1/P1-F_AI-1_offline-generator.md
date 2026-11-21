# P1-F · مولّد الأيام المحاكاة ⚠️ موعد صارم الليلة

| | |
| --- | --- |
| **العضو المسؤول** | AI-1 |
| **المرحلة** | 1: البنك الوهمي والبيانات (21 تشرين الثاني، 12:00 إلى 22:00) |
| **البوابة التي تخدمها** | G1 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `ai1/generator` |
| **يعتمد على** | P0-F |

---

## 1. قبل أن تبدأ

- [ ] **P0-F** · البيانات الأساسية للبنك (AI-1) مدمجة في `main`. الملف: `phase0/P0-F_AI-1_seed-data.md`
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b ai1/generator
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P1-F: مولّد الأيام المحاكاة ⚠️ موعد صارم الليلة`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (AI-1, files you own: simulator/offline_generator.py, simulator/distributions.py,
simulator/normal_day.py, notebooks/data_check.ipynb or scripts/plot_sim.py, docs/figures/*,
tests/unit/test_generator.py):

1. simulator/offline_generator.py --days 14 --seed 42 --start 2026-11-01 --out data/sim
   Produces data/sim/day_01.parquet ... day_14.parquet and meta.json exactly per docs/CONTRACTS.md.
   No services needed — pure generation using data/seed/.
   Realism requirements (put the parameters in simulator/distributions.py as constants):
   - Business days Sun–Thu; Fri/Sat volume ≈ 2% of a business day.
   - Intraday Asia/Amman profile: peak 09:00–12:00, dip 13:00–14:00, decline after 16:00,
     near zero 22:00–07:00. Model as a non-homogeneous Poisson process.
   - Channel mix and log-normal amounts: CliQ 70% (median ~80 JOD, cap 5,000),
     RTGS 20% (median ~15,000, cap 500,000), SWIFT 10% (median ~40,000, cap 2,000,000).
   - 5,000–20,000 payments per business day.
   - Each payment emits its full chain: CREATED, VALIDATED (+1–5 s), APPROVED (+2–40 min,
     checker from the maker's usual checkers 97% of the time, otherwise another checker),
     second APPROVED for amounts > 50,000 JOD by a distinct checker, LIMIT_CHECKED (+1–10 s),
     SIGN_REQUESTED (+5–120 s), SIGNED (+<1 s), SETTLED (+<1 s).
   - 3% of payments go to beneficiaries first seen that day.
   - Month-end payroll: last business day of the month 10:00–11:00, salary_batch via payroll_svc.
   - is_attack = false everywhere.
   Must run in < 5 minutes for 14 days. Use numpy vectorization; write with pyarrow.
2. normal_day.py --rate 10 --duration 600: sends live traffic through the real services
   (payments create -> approve -> check-limits -> submit) using the same distributions, with
   asyncio + httpx and a bounded concurrency; prints a summary every 10 s.
3. A plot script writing docs/figures/hourly_volume.png and amount_by_channel.png.

Tests: determinism (hash of day_01 identical across runs), every chain is valid per order and
maker != checker, dual approval above 50,000, timestamps increasing, channel mix within ±3%.

Verify:
  python simulator/offline_generator.py --days 14 --seed 42 --out data/sim
  pytest tests/unit/test_generator.py
If time is short, deliver days 01–03 first, push, notify AI-2 and AI-3, then complete the rest.
```

## 4. التحقق (تشغّله أنت)

```bash
python simulator/offline_generator.py --days 14 --seed 42 --out data/sim
  pytest tests/unit/test_generator.py
If time is short, deliver days 01–03 first, push, notify AI-2 and AI-3, then complete the rest.
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P2-G** · تدريب Markov على البيانات الحقيقية (AI-2)
- **P2-H** · تدريب Isolation Forest وملف الحدود الطبيعية (AI-3)
- **P3-E** · بيانات هجمات السيناريوهين 6 و9 (AI-1)

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
