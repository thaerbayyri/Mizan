# بطاقة دور الوكيل: `AI-3` (`IsolationForest`، `baselines.json`، الدمج، العتبات والتقييم)

> **المنسّق البشري:** `thaer` · **النطاق:** التقاط شذوذ «الحجم» و«الإيقاع» (السيناريو 6)، توحيد واجهة الشذوذ ودمج `Markov + IsolationForest` مع معايرة العتبات، توليد `baselines.json` لقاطع الدائرة، وتوحيد كل الأرقام بصدق.
> **المرجع العام:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md) · **المصدر الأصلي:** [`plan/jodi-tasks/TASKS.md`](../../../plan/jodi-tasks/TASKS.md)

---

## 1. الملفات المملوكة لهذا الدور (القائمة الموحدة والمحدّثة)

**ملفات موجودة حالياً `[STUB]`:**
- `guard/anomaly/__init__.py`, `guard/anomaly/stub.py`
- `guard/anomaly/features.py`, `guard/anomaly/iforest.py`, `guard/anomaly/train.py`

**ملفات جديدة مطلوبة بموجب مهام `P*.md` `[CREATE]`:**
- `guard/anomaly/README.md` (`P0-H`)
- `guard/anomaly/baselines.py`, `guard/anomaly/train_iforest.py` (`P2-H` — كانت مفقودة من `ROLE_PROMPT.md` القديم!)
- `guard/anomaly/combined.py`, `guard/anomaly/evaluate.py` (`P3-B`, `P3-C` — كانت مفقودة من `ROLE_PROMPT.md` القديم!)
- `tests/unit/test_anomaly_interface.py`, `tests/unit/test_features.py`, `tests/unit/test_iforest.py`, `tests/unit/test_baselines.py`, `tests/unit/test_numbers_consistency.py`
- `tests/scenarios/test_06_smurfing.py`, `tests/scenarios/test_10_normal_day.py`, وإكمال جزء الدمج في `tests/scenarios/test_09_collusion.py` (بعد `P3-A`)
- `results/ai_eval.md` (`P3-C`)
- مخرجات النماذج الموحّدة (في **`guard/anomaly/models/`**): `iforest.joblib`, `thresholds.json`, `baselines.json`

**مداخل الملفات المشتركة `[ENTRY]`:**
- `Makefile`: هدف `train` (اقترحه لـ `thaer` / `SEC-4` في `P3-B`).

**ممنوع لمسها `[FORBIDDEN]`:** `guard/anomaly/{markov,tokens,train_markov}.py` (ملك `AI-2`)، باقي `guard/*`, `bank/*`, `infra/*`, `simulator/*`, `dashboard/*`.

---

## 2. تسلسل المهام بالترتيب

| المرحلة | المهمة | العنوان | الفرع | يعتمد على | ملف البرومبت |
| --- | --- | --- | --- | --- | --- |
| 0 | `P0-H` | واجهة النموذج والنسخة الوهمية (`stub.py`) | `ai3/interface` | `P0-B` | [`P0-H`](../../../plan/tasks/phase0/P0-H_AI-3_anomaly-interface.md) |
| 1 | `P1-H` | الخصائص ونسخة IsolationForest الأولى | `ai3/iforest` | `P0-G`, `P0-H` | [`P1-H`](../../../plan/tasks/phase1/P1-H_AI-3_iforest-v1.md) |
| 2 | `P2-H` | تدريب IForest وتوليد `baselines.json` | `ai3/iforest-real` | `P1-F` | [`P2-H`](../../../plan/tasks/phase2/P2-H_AI-3_iforest-baselines.md) |
| 3 | `P3-B` | الدمج وضبط العتبة وربط الحارس (`train`) | `ai3/combined` | `P3-A`, `P2-H` | [`P3-B`](../../../plan/tasks/phase3/P3-B_AI-3_combined-thresholds.md) |
| 3 | `P3-C` | التقييم واختبارات السيناريوهات 6 و9 و10 | `ai3/eval` | `P3-B`, `P3-E` | [`P3-C`](../../../plan/tasks/phase3/P3-C_AI-3_eval-scenarios.md) |
| 4 | `P4-E` | توحيد الأرقام (`test_numbers_consistency.py`) | `ai3/numbers` | `P4-A` | [`P4-E`](../../../plan/tasks/phase4/P4-E_AI-3_numbers-consistency.md) |

---

## 3. التسليمات والربط مع الأدوار الأخرى

- **يستلم من:** `AI-1` (`data/sim/day_01..14.parquet`, `simulator/attacks/scenarios.py`), `AI-2` (`sample_events.json`, `markov.py` + `markov.joblib`), `SEC-4` (`results/metrics.md` لمهمة `P4-E`).
- **يسلّم إلى:**
  - `SEC-4`: `guard/anomaly/stub.py` (بوابة `G0`)، ثم `anomaly.score` الحقيقية (`combined`) + `MODEL_DEGRADED` + `results/ai_eval.md`.
  - `SEC-3`: `guard/anomaly/models/baselines.json` مطابق تماماً لمخطط JSON Schema في `docs/CONTRACTS.md` §3 (يفك حظر `P3-D`).

---

## 4. تنبيهات خاصة بدور `AI-3`

1. **فصل البيانات الصارم:** `day_01..12` تدريب، `day_13` معايرة العتبات (`HOLD <= 0.4%`)، `day_14` اختبار محجوز فقط (ممنوع استخدامه في التدريب أو المعايرة).
2. **نفس كود الخصائص (`features.py`)** يعمل في مسارين: ملفات parquet أثناء التدريب، ونافذة حية من Redis داخل الحارس. **ممنوع `pandas` في المسار الحار** — ميزانية `anomaly.score` أقل من **`10ms`**.
3. **الدمج (`combined.py`):** الدرجة = `max(markov_pct, iforest_pct)`، و`is_anomalous = True` إذا تجاوز أي من النموذجين عتبته؛ `top_factors` عربية بحد أقصى 3 ومنزوعة التكرار. **عند أي استثناء:** يُرجع الحارس `UNUSUAL_SEQUENCE` (→ `HOLD`) ولا يمنع (`BLOCK`) أبداً.
4. **معلمات IsolationForest:** `n_estimators=200`, `contamination="auto"`, `random_state=42`.
5. **المسار الموحّد:** **`guard/anomaly/models/`** (وليس `models/`).
6. **توافق الساعات في `baselines.json`:** المفاتيح `"0"` إلى `"23"` بتوقيت `Asia/Amman`، مع اختبار يتحقق من schema draft 2020-12.

---

## 5. قالب إطلاق سريع للوكيل

```text
Role: AI-3 (IsolationForest, Baselines, Combined Model, Thresholds, Evaluation, Numbers Consistency)
Instructor: docs/plans/AI_AGENT_INSTRUCTOR.md
Role spec: docs/plans/roles/role-ai3-iforest-eval.md
Task: [TASK_ID] — read plan/tasks/phase[N]/[TASK_FILE].md and docs/plans/phases/phase-[N]-*.md
Branch: [BRANCH]
Follow Plan -> wait for "go" -> Implement -> Ruff & Verify -> Final Report.
```
