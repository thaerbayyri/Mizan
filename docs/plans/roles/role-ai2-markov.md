# بطاقة دور الوكيل: `AI-2` (نموذج التسلسل `Markov` والتشغيل النظيف)

> **المنسّق البشري:** `thaer` · **النطاق:** التقاط «الطريقة» غير المألوفة حتى لو بدت كل خطوة صحيحة (خط الدفاع الأساسي ضد تواطؤ موظفين — السيناريو 9)، ثم التحقق من التشغيل من الصفر بدون إنترنت.
> **المرجع العام:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md) · **المصدر الأصلي:** [`plan/jodi-tasks/TASKS.md`](../../../plan/jodi-tasks/TASKS.md)

---

## 1. الملفات المملوكة لهذا الدور (القائمة الموحدة والمحدّثة)

**ملفات موجودة حالياً `[STUB]`:**
- `guard/anomaly/markov.py`

**ملفات جديدة مطلوبة بموجب مهام `P*.md` `[CREATE]`:**
- `tests/fixtures/sample_events.json`, `tests/fixtures/make_samples.py`, `tests/unit/test_fixtures.py` (`P0-G`)
- `guard/anomaly/tokens.py` (`P1-G`, `P3-A` — كانت مفقودة من `ROLE_PROMPT.md` القديم!)
- `guard/anomaly/train_markov.py` (`P2-G` — كانت مفقودة من `ROLE_PROMPT.md` القديم!)
- `tests/unit/test_markov.py`
- `results/markov_eval.md` (`P2-G`)
- `tests/scenarios/test_09_collusion.py` (جزء تأكيدات Markov في `P3-A`؛ `AI-3` يكمل جزء الدمج في `P3-C` بالتسلسل)
- `scripts/clean_run.sh`, `docs/OFFLINE.md` (`P4-G`)
- مخرج النموذج الموحّد: **`guard/anomaly/models/markov.joblib`** (وليس `models/`)

**مداخل الملفات المشتركة `[ENTRY]`:**
- `Makefile`: هدف `prefetch` (موجود مبدئياً — مراجعة وتنسيق مع `thaer` في `P4-G`).

**ممنوع لمسها `[FORBIDDEN]`:** `guard/anomaly/{__init__,stub,features,iforest,combined,train,evaluate,baselines,train_iforest}.py` (ملك `AI-3`)، باقي `guard/*`, `bank/*`, `infra/*`, `simulator/*`, `dashboard/*`, `docker-compose.yml`.

---

## 2. تسلسل المهام بالترتيب

| المرحلة | المهمة | العنوان | الفرع | يعتمد على | ملف البرومبت |
| --- | --- | --- | --- | --- | --- |
| 0 | `P0-G` | عينة الأحداث اليدوية (`sample_events.json`) | `ai2/fixtures` | `P0-B` | [`P0-G`](../../../plan/tasks/phase0/P0-G_AI-2_sample-fixtures.md) |
| 1 | `P1-G` | رموز الأحداث ونسخة Markov الأولى | `ai2/markov` | `P0-G` | [`P1-G`](../../../plan/tasks/phase1/P1-G_AI-2_markov-v1.md) |
| 2 | `P2-G` | تدريب Markov على البيانات الحقيقية | `ai2/markov-real` | `P1-F` | [`P2-G`](../../../plan/tasks/phase2/P2-G_AI-2_markov-real.md) |
| 3 | `P3-A` | تسليم Markov النهائي (S09 جزء Markov) | `ai2/markov-final` | `P2-G` | [`P3-A`](../../../plan/tasks/phase3/P3-A_AI-2_markov-final.md) |
| 4 | `P4-G` | التشغيل من الصفر على جهاز نظيف | `ai2/clean-run` | `G3` | [`P4-G`](../../../plan/tasks/phase4/P4-G_AI-2_clean-run.md) |

---

## 3. التسليمات والربط مع الأدوار الأخرى

- **يستلم من:** `SEC-4` (`contracts.py`), `AI-1` (`data/sim/day_01..14.parquet` لمهمة `P2-G`).
- **يسلّم إلى:**
  - `AI-3`: `tests/fixtures/sample_events.json` (لـ `P1-H`) و`markov.py` + `tokens.py` + `guard/anomaly/models/markov.joblib` (لـ `P3-B`).
  - `thaer`: `scripts/clean_run.sh` و`docs/OFFLINE.md` (بوابة `G4`).

---

## 4. تنبيهات خاصة بدور `AI-2`

1. **رموز الأحداث (`tokens.py`):** تشمل النوع والسياق + فئة الساعة (`work` 08–16 / `evening` 16–22 / `night`) + فئة المبلغ (`S < 1,000` / `M <= 50,000` / `L > 50,000`) + `pair=known|new` + `ben=known|new`.
2. **التدريب:** على `day_01..12` فقط (ممنوع لمس `day_14` في التدريب)، مع Laplace smoothing `alpha=1`. القياس على `day_13` عند العتبات `0.95`, `0.99`, `0.995`.
3. **جودة `top_factors`:** نصوص **عربية مفهومة** فقط (أندر انتقالين)، وممنوع تسريب رموز خام مثل `pair=new` في المخرجات.
4. **السرعة:** زمن `score` لدفعة واحدة أقل من **`2ms`**.
5. **مسار الحفظ:** **`guard/anomaly/models/markov.joblib`**.
6. **ملاحظة Windows (`P4-G`):** `scripts/clean_run.sh` يحتاج `bash` (Git Bash أو WSL) — أضف مكافئ PowerShell في `docs/OFFLINE.md`.

---

## 5. قالب إطلاق سريع للوكيل

```text
Role: AI-2 (Markov Sequence Model & Clean-Machine Offline Run)
Instructor: docs/plans/AI_AGENT_INSTRUCTOR.md
Role spec: docs/plans/roles/role-ai2-markov.md
Task: [TASK_ID] — read plan/tasks/phase[N]/[TASK_FILE].md and docs/plans/phases/phase-[N]-*.md
Branch: [BRANCH]
Follow Plan -> wait for "go" -> Implement -> Ruff & Verify -> Final Report.
```
