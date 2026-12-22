# المرحلة 3 · دمج الذكاء الاصطناعي (`Phase 3` · Gate `G3`)

> **الهدف:** دمج `Markov` و`IsolationForest` في `anomaly.score` الحقيقية (مع إبقاء `stub` كخيار احتياطي)، ضبط العتبات على `day_13` (`HOLD <= 0.4%`)، تفعيل الحدود الديناميكية لقاطع الدائرة من `baselines.json`، والتحقق من السيناريوهات **6، 7، 9، 10** مع زمن `/authorize` `p95 < 50ms`.
> **المرجع:** [`docs/BUILD_SEQUENCE.md`](../../BUILD_SEQUENCE.md) · **السجل:** [`docs/GATES.md`](../../GATES.md) · **الدليل:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md)
> **الحالة الحالية:** `PENDING` (تبدأ بعد إغلاق `G2`)

---

## 1. المتطلبات المسبقة قبل الإطلاق

- [ ] **Gate `G2` = `PASS`** في [`docs/GATES.md`](../../GATES.md).
- [ ] `P2-G` (Markov حقيقي) و`P2-H` (IForest + `guard/anomaly/models/baselines.json`) مدمجان في `main`.

---

## 2. موجات إطلاق الوكلاء (Spawn Waves)

```mermaid
flowchart LR
    G2["Gate G2 PASS"] --> W1
    subgraph W1["Wave 1 — 3 وكلاء متوازيين"]
        A["P3-A · AI-2 (markov final)"]
        D["P3-D · SEC-3 (breaker dynamic + S07)"]
        E["P3-E · AI-1 (scenario 6 & 9 data)"]
    end
    A --> B["Wave 2: P3-B · AI-3 (combined + thresholds + train)"]
    B --> C["Wave 3: P3-C · AI-3 (evaluate + S06/S09/S10)"]
    E --> C
    B --> F["Wave 3: P3-F · SEC-4 (integration review + G3)"]
    D --> F
    C --> Gate["Gate G3 (docs/GATES.md)"]
    F --> Gate
```

### جدول المهام

| الموجة | المهمة | العنوان | الدور | الفرع | يعتمد على | ملف البرومبت |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `P3-A` | تسليم Markov النهائي (S09 جزء Markov) | [`AI-2`](../roles/role-ai2-markov.md) | `ai2/markov-final` | `P2-G` | [`P3-A`](../../../plan/tasks/phase3/P3-A_AI-2_markov-final.md) |
| 1 | `P3-D` | الحدود الديناميكية لقاطع الدائرة (S07) | [`SEC-3`](../roles/role-sec3-containment.md) | `sec3/dynamic-breaker` | `P2-H` (`baselines.json`) | [`P3-D`](../../../plan/tasks/phase3/P3-D_SEC-3_breaker-dynamic.md) |
| 1 | `P3-E` | مولّدات بيانات هجمات السيناريوهين 6 و9 | [`AI-1`](../roles/role-ai1-data-dashboard.md) | `ai1/scenario-data` | `P1-F` | [`P3-E`](../../../plan/tasks/phase3/P3-E_AI-1_scenario-data.md) |
| 2 | `P3-B` | الدمج وضبط العتبة وربط الحارس (`train`) | [`AI-3`](../roles/role-ai3-iforest-eval.md) | `ai3/combined` | `P3-A`, `P2-H` | [`P3-B`](../../../plan/tasks/phase3/P3-B_AI-3_combined-thresholds.md) |
| 3 | `P3-C` | التقييم واختبارات السيناريوهات 6 و9 و10 | [`AI-3`](../roles/role-ai3-iforest-eval.md) | `ai3/eval` | `P3-B`, `P3-E` | [`P3-C`](../../../plan/tasks/phase3/P3-C_AI-3_eval-scenarios.md) |
| 3 | `P3-F` | مراجعة الدمج والربط النهائي وإغلاق `G3` | [`SEC-4`](../roles/role-sec4-lead-integration.md) | `sec4/integration` | `P3-B`, `P3-D` | [`P3-F`](../../../plan/tasks/phase3/P3-F_SEC-4_integration-review.md) |

---

## 3. ميزانيات الأداء والقيود الحاكمة

| القيد | الحد الأعلى / الشرط |
| --- | --- |
| `markov.score` | `< 2ms` لكل دفعة |
| `anomaly.score` الكلي (`combined`) | `< 10ms` (ممنوع استخدام `pandas` في المسار الحار) |
| `/authorize` `p95` | `< 50ms` تحت حركة `normal_day.py --rate 10 --duration 300` |
| نسبة `HOLD` بسبب النموذج على `day_13` | `<= 0.4%` (لإبقاء الإجمالي تحت `0.5%` على `day_14`) |
| صلاحية الذكاء الاصطناعي | يضيف `UNUSUAL_SEQUENCE` (→ `HOLD`) فقط؛ **لا يمنع (`BLOCK`/`FREEZE`) وحده أبداً** |
| نصوص `top_factors` | عربية مفهومة (بحد أقصى 3)، دون رموز داخلية مثل `pair=new` |
| مسار الملفات | `guard/anomaly/models/{markov.joblib,iforest.joblib,thresholds.json,baselines.json}` |

---

## 4. تنسيق الملفات المشتركة داخل Phase 3

- **`Makefile` target `train`:** يقترحه `AI-3` في `P3-B`، ويطبّقه `thaer` / `SEC-4` (في `P3-F` إن لزم).
- **`docker-compose.yml` (`guard`):** ضبط `ANOMALY_BACKEND=combined` كافتراضي وربط مجلد `guard/anomaly/models/` للقراءة فقط (`:ro`).
- **`tests/scenarios/test_09_collusion.py`:** مشترك على مرحلتين — `P3-A` (`AI-2`) يكتب تحقق مستوى Markov، و`P3-C` (`AI-3`) يضيف تحقق الدمج الكامل بالتسلسل (لا تزامن).

---

## 5. أوامر التحقق وإغلاق بوابة `G3`

```powershell
# PowerShell
python -m guard.anomaly.train
$env:ANOMALY_BACKEND = "combined"
docker compose up -d --build guard
python simulator/normal_day.py --rate 10 --duration 300
python -m ruff check . && python -m ruff format --check .
python -P -m pytest -m "not integration"
python -P -m pytest -m scenario -k "06 or 07 or 09 or 10"
python -P -m pytest -m integration
```

**معايير إغلاق `G3`:**
- [ ] `GET /health` على الحارس يُظهر النموذج محمّلاً وغير متدهور (`MODEL_DEGRADED = false`).
- [ ] `results/ai_eval.md` مولَّد بسكربت ويعرض الأرقام الحقيقية على `day_14` و`6` و`9`.
- [ ] جميع السيناريوهات الـ **12** خضراء (`01`…`12`).
- [ ] `P3-F` حدّث [`docs/GATES.md`](../../GATES.md) بـ `PASS` مع الأوامر والنتائج.
