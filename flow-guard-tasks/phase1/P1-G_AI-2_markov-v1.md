# P1-G · رموز الأحداث ونسخة Markov الأولى

| | |
| --- | --- |
| **العضو المسؤول** | AI-2 |
| **المرحلة** | 1: البنك الوهمي والبيانات (21 تشرين الثاني، 12:00 إلى 22:00) |
| **البوابة التي تخدمها** | G1 (التفاصيل في `docs/BUILD_SEQUENCE.md`) |
| **الفرع** | `ai2/markov` |
| **يعتمد على** | P0-G |

---

## 1. قبل أن تبدأ

- [ ] **P0-G** · عينة الأحداث اليدوية (AI-2) مدمجة في `main`. الملف: `phase0/P0-G_AI-2_sample-fixtures.md`
- [ ] قرأت قسمك في `docs/TEAM_TASKS.md`.
- [ ] الملفات `docs/SPEC.md` و`docs/CONTRACTS.md` و`docs/TEAM_TASKS.md` موجودة في `main`.

## 2. خطوات التنفيذ

1. جهّز الفرع:

```bash
git checkout main && git pull
git checkout -b ai2/markov
```

2. افتح Claude Code (أو أي وكيل برمجة) في جذر المستودع.
3. الصق البرومبت **كاملاً** في الوكيل. المقدمة الثابتة مضمّنة في أوله، فلا تحتاج لصقها منفصلة.
4. **راجع خطة الوكيل** قبل أن يكتب الكود. تأكد أن كل الملفات التي ينوي تعديلها من ملفاتك أنت، ثم اكتب `go`.
5. عندما ينتهي، شغّل أوامر التحقق في القسم 4 **بنفسك**.
6. افتح Pull Request إلى `main` بعنوان `P1-G: رموز الأحداث ونسخة Markov الأولى`. في الوصف ضع ملخص الوكيل، وأي طلبات لأعضاء آخرين.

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

Task (AI-2, files you own: guard/anomaly/tokens.py, guard/anomaly/markov.py,
tests/unit/test_markov.py):

1. tokens.py: tokenize(chain: list[Event], context: TokenContext) -> list[str].
   Each event becomes "<TYPE>|<channel>|h=<work|evening|night>|a=<S|M|L>" and the chain is wrapped
   with "<START>|<service_id>|<op_type>" and "<END>". Extra tokens inserted after APPROVED:
   "pair=<known|new>" (maker/checker pair seen in training) and after CREATED: "ben=<known|new>".
   Hour buckets in Asia/Amman: work 08–16, evening 16–22, night otherwise.
   Amount buckets: S < 1,000; M ≤ 50,000; L > 50,000. TokenContext carries the known pairs and
   known beneficiaries sets (built from training data).
2. markov.py:
   - class MarkovModel: fit(chains_by_service), score_raw(tokens) -> mean negative log prob,
     score(tokens) -> (percentile in [0,1] vs training score distribution, top_factors).
   - First-order transitions per service_id, Laplace smoothing alpha=1 over the vocabulary,
     unseen tokens map to "<UNK>".
   - top_factors: the 2 lowest-probability transitions, translated to Arabic via a dict in
     markov.py, e.g. ("APPROVED|...|h=night", "pair=new") -> "موافقة ليلية من زوج موظفين لم يعملا معاً من قبل".
     Never expose raw tokens to the user.
   - save(path)/load(path) with joblib.
   Train now on tests/fixtures/sample_events.json only.

Tests: collusion samples score higher than all normal samples; scoring is deterministic;
score() < 2 ms per chain; top_factors are Arabic strings without "|" or "=".

Verify: pytest tests/unit/test_markov.py
```

## 4. التحقق (تشغّله أنت)

```bash
pytest tests/unit/test_markov.py
```

المهمة لا تُعتبر منتهية إلا إذا نجحت كل الأوامر، وكان `ruff check .` نظيفاً.

## 5. عند الانتهاء

بعد دمج الـ PR، أبلغ أصحاب هذه المهام لأنهم ينتظرونك:

- لا توجد مهمة تنتظر هذه المهمة مباشرة. أبلغ القائد SEC-4 عند الدمج.

**إذا تعطلت أكثر من ساعة:** اكتب في مجموعة الفريق ما المشكلة، وماذا جرّبت، وماذا تحتاج.
