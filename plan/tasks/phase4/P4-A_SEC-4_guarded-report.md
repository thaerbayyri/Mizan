# P4-A · الهجوم مع الحارس والتقرير

| | |
| --- | --- |
| **العضو المسؤول** | SEC-4 (ثائر) |
| **المرحلة** | 4: التحقق الكامل والأرقام (23 تشرين الثاني) |
| **البوابة التي تخدمها** | G4 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `sec4/report` |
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
git checkout -b sec4/report
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P4-A: الهجوم مع الحارس والتقرير`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (SEC-4, files you own: scripts/run_guarded.py, scripts/report.py, scripts/run_all_scenarios.py,
results/*):

1. run_guarded.py: same seed and parameters as run_baseline.py but SIGNER_MODE=guarded; writes
   results/guarded.json {loss_jod, protected_jod, attack_requests, first_malicious_at,
   first_block_or_freeze_at, detection_seconds, decisions_by_type}.
2. run_all_scenarios.py: runs pytest -m scenario with junit XML to results/scenarios.xml.
3. report.py builds results/metrics.md (Arabic headings) with:
   - Table of 12 scenarios: #, scenario, control, expected, actual, PASS/FAIL (from the XML).
   - The 4 metrics: loss vs baseline (% of baseline), detection time, false positives
     (from results/ai_eval.md data, not retyped), p95 latency (from results/bench.json).
   - Comparison line with Binance: 20:05 → ~22:30 UTC manual stop vs our detection_seconds.
   - Honest notes: simulated data; any missed target stated plainly.

Verify: make baseline && make guarded && python scripts/run_all_scenarios.py && python scripts/report.py
```

## 4. التحقق (تشغّله أنت)

```bash
make baseline && make guarded && python scripts/run_all_scenarios.py && python scripts/report.py
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- **P4-E** · توحيد الأرقام (AI-3)

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
