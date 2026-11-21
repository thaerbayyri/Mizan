# P2-A · الحاوية الدخيلة وخط الأساس للهجوم

| | |
| --- | --- |
| **العضو المسؤول** | SEC-4 (ثائر) |
| **المرحلة** | 2: الهجوم والحارس الحتمي (21 تشرين الثاني ليلاً حتى 22 تشرين الثاني 14:00) |
| **البوابة التي تخدمها** | G2 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `sec4/attack` |
| **يعتمد على** | G1 |

---

## 1. قبل أن تبدأ

- [ ] **البوابة G1** متحققة ومسجلة في `docs/GATES.md`. شروطها في `docs/BUILD_SEQUENCE.md`.
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b sec4/attack
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P2-A: الحاوية الدخيلة وخط الأساس للهجوم`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (SEC-4, files you own: simulator/attacks/rogue/Dockerfile, simulator/attacks/rogue/attacker.py,
simulator/attacks/binance_replay.py, scripts/run_baseline.py, docker-compose.yml profile "attack",
tests/integration/test_baseline_attack.py):

Reproduce the Binance pattern from docs/SPEC.md §5.12:
1. rogue image: a DIFFERENT Dockerfile (e.g. python:3.11-alpine base, extra package) so its image
   id differs from payments_svc. It mounts infra/secrets/certs/stolen/ and infra/secrets/keys/stolen/
   (copies of payments_svc credentials). attacker.py signs its requests and events with the stolen
   key and presents the stolen cert.
2. binance_replay.py --duration 120 --rate 50 --channels swift,rtgs,cliq --seed 42 --target auto:
   concurrent sign requests to attacker beneficiaries (is_attacker=true) from many accounts,
   amounts shaped like real traffic but skewed large on SWIFT/RTGS, NO approval chain
   (it may emit a fake CREATED to look plausible). target=auto -> signer directly when
   SIGNER_MODE=legacy, guard /authorize when guarded. Records every request with timestamp
   and response to results/attack_<mode>.jsonl.
3. scripts/run_baseline.py: ensures SIGNER_MODE=legacy, runs normal_day.py in the background at
   rate 5, starts the rogue container, runs the replay, then reads signer /stats and writes
   results/baseline.json {loss_jod, attack_requests, successful, duration_s, started_at, ended_at}.
4. compose: rogue service under profile "attack" on bank_net.

Integration test: in legacy mode the replay for 10 s yields loss_jod > 0 and successful > 0.

Verify: make baseline   → results/baseline.json shows a large loss
```

## 4. التحقق (تشغّله أنت)

```bash
make baseline   → results/baseline.json shows a large loss
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- لا توجد مهمة تنتظر هذه المهمة مباشرة. أبلغ القائد SEC-4 عند الدمج.

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
