# P4-D · إكمال لوحة المراقبة

| | |
| --- | --- |
| **العضو المسؤول** | AI-1 |
| **المرحلة** | 4: التحقق الكامل والأرقام (23 تشرين الثاني) |
| **البوابة التي تخدمها** | G4 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `ai1/dashboard-final` |
| **يعتمد على** | P2-J، P2-F، P3-D |

---

## 1. قبل أن تبدأ

- [ ] **P2-J** · هيكل لوحة المراقبة (AI-1) مدمجة في `main`. الملف: `phase2/P2-J_AI-1_dashboard-v1.md`
- [ ] **P2-F** · العمليات الحساسة وقائمة المراجعة وربط قاطع الدائرة (SEC-3) مدمجة في `main`. الملف: `phase2/P2-F_SEC-3_sensitive-review.md`
- [ ] **P3-D** · الحدود الديناميكية للقاطع والسيناريو 7 (SEC-3) مدمجة في `main`. الملف: `phase3/P3-D_SEC-3_breaker-dynamic.md`
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b ai1/dashboard-final
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P4-D: إكمال لوحة المراقبة`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (AI-1, files you own: dashboard/*):

Complete the dashboard for the live demo:
- Circuit breaker panel: per channel + global level with colors and the Arabic reason; two-person
  reset form (operator id 1, operator id 2) calling POST /breaker/reset twice.
- Review queue: pending HOLDs with reasons; approve/reject with reviewer id.
- Audit panel: head hash, row count, button "التحقق من سلامة السجل" running the verify logic
  (call scripts/verify_audit.py as a module) and showing OK or the broken row.
- Live loss chart over time (loss_jod per second) — this is the key visual of the demo:
  in legacy mode it climbs steeply; in guarded mode it stays flat.
- Decision rate chart by type.
- "Demo controls" sidebar hidden behind env DEMO_CONTROLS=1: buttons to start normal traffic,
  start the attack, toggle mode (these call make targets via subprocess).
Everything must work offline. Test at 1280×720 (projector resolution).

Verify: run make demo-dry (or manually: normal traffic + attack in both modes) and save
screenshots docs/figures/dashboard_legacy.png and dashboard_guarded.png.
```

## 4. التحقق (تشغّله أنت)

```bash
run make demo-dry (or manually: normal traffic + attack in both modes) and save
screenshots docs/figures/dashboard_legacy.png and dashboard_guarded.png.
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- لا توجد مهمة تنتظر هذه المهمة مباشرة. أبلغ القائد SEC-4 عند الدمج.

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
