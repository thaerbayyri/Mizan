# P2-J · هيكل لوحة المراقبة

| | |
| --- | --- |
| **العضو المسؤول** | AI-1 |
| **المرحلة** | 2: الهجوم والحارس الحتمي (21 تشرين الثاني ليلاً حتى 22 تشرين الثاني 14:00) |
| **البوابة التي تخدمها** | G2 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `ai1/dashboard` |
| **يعتمد على** | P1-A، P1-C. وواجهة `/decisions` من P2-E عند دمجها |

---

## 1. قبل أن تبدأ

- [ ] **P1-A** · خدمات البنك ومسجّل الأحداث (M1) (SEC-4 (ثائر)) مدمجة في `main`. الملف: `phase1/P1-A_SEC-4_bank-services.md`
- [ ] **P1-C** · بوابة التوقيع بالوضع القديم (SEC-1) مدمجة في `main`. الملف: `phase1/P1-C_SEC-1_signer-legacy.md`
- [ ] **P2-E** · واجهة الحارس ومنطق القرار (SEC-4 (ثائر)) مدمجة في `main`. الملف: `phase2/P2-E_SEC-4_guard-api-decision.md`
- [ ] ملاحظة: P1-A، P1-C. وواجهة `/decisions` من P2-E عند دمجها
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b ai1/dashboard
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P2-J: هيكل لوحة المراقبة`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (AI-1, files you own: dashboard/app.py, dashboard/components/*.py, dashboard/Dockerfile,
docker-compose.yml entry for dashboard):

Build a Streamlit dashboard in Arabic, right-to-left (inject CSS: direction: rtl; text-align:
right; use a font that supports Arabic such as "Noto Kufi Arabic" bundled locally — no internet at
runtime). Auto-refresh every 1 s (streamlit autorefresh via st.rerun with a timer, no external
component that needs internet).
Version 1 (this task):
- Mode banner: "الوضع: بدون حارس" (red) or "الوضع: محمي بالحارس" (green) from env SIGNER_MODE.
- Big counters: «المبلغ المسروق» (signer /stats loss_jod), «المبلغ الذي تمت حمايته»
  (sum of amounts in BLOCK/FREEZE decisions), «عدد العمليات».
- Live table of the last 50 decisions from guard GET /decisions (time, service, channel, amount,
  decision colored ALLOW green / HOLD amber / BLOCK red / FREEZE dark red, Arabic reason).
  If the guard is not running (legacy mode), show the last 50 ledger rows instead.
Read-only DB access with the dashboard_ro role. Format amounts as JOD with thousands separators.

Verify: make up && open http://localhost:8501 while normal_day.py runs; take a screenshot to
docs/figures/dashboard_v1.png.
```

## 4. التحقق (تشغّله أنت)

```bash
make up && open http://localhost:8501 while normal_day.py runs; take a screenshot to
docs/figures/dashboard_v1.png.
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P4-D** · إكمال لوحة المراقبة (AI-1)

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
