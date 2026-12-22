# المرحلة 2 · الهجوم والحارس الحتمي (`Phase 2` · Gate `G2`)

> **الهدف:** إثبات نجاح هجوم Binance بدون الحارس (`results/baseline.json`)، ثم بناء كل الضوابط الحتمية للحارس (`mTLS + attestor + provenance + state_machine + idempotency + guard token + guarded signer + sensitive_ops + review_queue`) بحيث يُمنع أول طلب خبيث فوراً.
> **ملاحظة ترقيم:** المرحلة 2 تتخطى `P2-I` (التسلسل `P2-A`…`P2-H` ثم `P2-J`؛ الإجمالي **9 مهام**).
> **المرجع:** [`docs/BUILD_SEQUENCE.md`](../../BUILD_SEQUENCE.md) · **السجل:** [`docs/GATES.md`](../../GATES.md) · **الدليل:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md)
> **الحالة الحالية:** `PENDING` (تبدأ بعد إغلاق `G1`)

---

## 1. المتطلبات المسبقة قبل الإطلاق

- [ ] **Gate `G1` = `PASS`** في [`docs/GATES.md`](../../GATES.md).
- [ ] `data/sim/day_01..14.parquet` جاهزة لتدريب `P2-G` و`P2-H`.
- [ ] **قرار `thaer` النهائي بشأن رموز الأسباب الـ 4 الإضافية** قبل إطلاق `P2-E`:
  `UNAUTHORIZED_EMITTER`, `DUAL_APPROVAL_MISSING`, `CHAIN_MISMATCH`, `OP_NOT_ALLOWED`.

---

## 2. موجات إطلاق الوكلاء (Spawn Waves)

```mermaid
flowchart LR
    G1["Gate G1 PASS"] --> W1
    subgraph W1["Wave 1 — 6 مهام مستقلة"]
        A["P2-A · SEC-4 (rogue + baseline)"]
        B["P2-B · SEC-2 (policies + state machine + idempotency)"]
        C["P2-C · SEC-1 (mTLS + attestor + provenance)"]
        G["P2-G · AI-2 (markov real)"]
        H["P2-H · AI-3 (iforest + baselines.json)"]
        J["P2-J · AI-1 (dashboard v1)"]
    end
    B --> E["Wave 2: P2-E · SEC-4 (guard API + decision + reasons + token)"]
    C --> E
    E --> D["Wave 3: P2-D · SEC-1 (signer guarded + S11)"]
    E --> F["Wave 3: P2-F · SEC-3 (sensitive ops + review + S08)"]
    D --> Gate["Gate G2 (docs/GATES.md)"]
    F --> Gate
    G --> Gate
    H --> Gate
    J --> Gate
```

### جدول المهام

| الموجة | المهمة | العنوان | الدور | الفرع | يعتمد على | ملف البرومبت |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `P2-A` | الحاوية الدخيلة وخط الأساس للهجوم | [`SEC-4`](../roles/role-sec4-lead-integration.md) | `sec4/attack` | `G1` | [`P2-A`](../../../plan/tasks/phase2/P2-A_SEC-4_rogue-baseline.md) |
| 1 | `P2-B` | السياسات وآلة الحالات ومنع التكرار (S02–S05) | [`SEC-2`](../roles/role-sec2-state-machine.md) | `sec2/state-machine` | `P0-D` | [`P2-B`](../../../plan/tasks/phase2/P2-B_SEC-2_state-machine.md) |
| 1 | `P2-C` | mTLS وإثبات المصدر وتثبيت الصور (S01) | [`SEC-1`](../roles/role-sec1-provenance.md) | `sec1/provenance` | `P0-C` | [`P2-C`](../../../plan/tasks/phase2/P2-C_SEC-1_mtls-provenance.md) |
| 1 | `P2-G` | تدريب Markov على البيانات الحقيقية | [`AI-2`](../roles/role-ai2-markov.md) | `ai2/markov-real` | `P1-F` | [`P2-G`](../../../plan/tasks/phase2/P2-G_AI-2_markov-real.md) |
| 1 | `P2-H` | تدريب IForest و`guard/anomaly/models/baselines.json` | [`AI-3`](../roles/role-ai3-iforest-eval.md) | `ai3/iforest-real` | `P1-F` | [`P2-H`](../../../plan/tasks/phase2/P2-H_AI-3_iforest-baselines.md) |
| 1 | `P2-J` | هيكل لوحة المراقبة (`dashboard v1`) | [`AI-1`](../roles/role-ai1-data-dashboard.md) | `ai1/dashboard` | `P1-A`, `P1-C` (`P2-E` لـ `/decisions`) | [`P2-J`](../../../plan/tasks/phase2/P2-J_AI-1_dashboard-v1.md) |
| 2 | `P2-E` | واجهة الحارس ومنطق القرار و`reasons.py` و`token.py` | [`SEC-4`](../roles/role-sec4-lead-integration.md) | `sec4/guard-api` | `P2-B`, `P2-C`, `P1-D`, `P1-E`, `P0-H` | [`P2-E`](../../../plan/tasks/phase2/P2-E_SEC-4_guard-api-decision.md) |
| 3 | `P2-D` | بوابة التوقيع بالوضع المحمي + fail-closed (S11) | [`SEC-1`](../roles/role-sec1-provenance.md) | `sec1/signer-guarded` | `P2-C`, `P0-D`, `P2-E` | [`P2-D`](../../../plan/tasks/phase2/P2-D_SEC-1_signer-guarded.md) |
| 3 | `P2-F` | العمليات الحساسة وقائمة المراجعة وربط القاطع (S08) | [`SEC-3`](../roles/role-sec3-containment.md) | `sec3/sensitive-review` | `P2-E` | [`P2-F`](../../../plan/tasks/phase2/P2-F_SEC-3_sensitive-review.md) |

---

## 3. تنسيق الملفات المشتركة داخل Phase 2

- **`docker-compose.yml`:** يُعدَّل على الترتيب (لا تزامن):
  1. `P2-A` (ملف تعريف `attack` لـ `rogue`).
  2. `P2-C` (`guard_nginx`, `signer_nginx`, `docker-proxy`).
  3. `P2-J` (`dashboard`: **غيّر المنفذ من `8501:8000` إلى `8501:8501`** وhealthcheck إلى `http://localhost:8501/_stcore/health`).
  4. `P2-E` (`guard` على شبكة `guard_internal` **فقط** — لا تُضفه إلى `bank_net` أبداً).
- **`guard/api.py` (ملك `SEC-4`):** بعد `P2-F` يضيف `thaer` / `SEC-4` سطر `include_router` لربط `guard/api_review.py` من `SEC-3`.
- **`guard/reasons.py` (ملك `SEC-4`):** يضم جميع الرموز الـ 14 من `CONTRACTS.md` + الـ 4 الإضافية المعتمدة من `thaer` بنص عربي وإنجليزي.
- **مسار النماذج:** `P2-G` و`P2-H` يكتبان في **`guard/anomaly/models/`** (وليس `models/`).

---

## 4. ملاحظات أمنية وتقنية حرجة

- **ملاحظة IP في `attestor.py` (`P2-C`):** nginx يرى IP العميل على شبكة `bank_net`؛ يجب ربط عنوان `bank_net` بمعرّف الصورة (`ImageID`). إذا فشل `docker-socket-proxy` فالنتيجة `None` → `UNTRUSTED_SOURCE` (fail-closed).
- **اختبار `P2-C` لـ nginx:** حافظ على `127.0.0.1` في healthchecks لحاويات Alpine nginx.
- **ملاحظة `P2-J`:** يمكن بناء هيكل اللوحة مبكراً في Wave 1 ثم ربط `/decisions` فور دمج `P2-E`.

---

## 5. أوامر التحقق وإغلاق بوابة `G2`

```powershell
# PowerShell
python scripts/pin_images.py
python -m ruff check . && python -m ruff format --check .
python -P -m pytest -m "not integration"
python -P -m pytest -m scenario -k "02 or 03 or 04 or 05 or 08"
# مع تشغيل Docker في وضع guarded:
$env:SIGNER_MODE = "guarded"
docker compose --profile attack up -d --build
python -P -m pytest -m integration tests/integration/test_guard_flow.py tests/integration/test_signer_guarded.py tests/scenarios/test_01_rogue_container.py tests/scenarios/test_11_fail_closed.py
```

**معايير إغلاق `G2`:**
- [ ] `results/baseline.json` يثبت خسارة كبيرة في وضع `legacy`.
- [ ] السيناريوهات **1، 2، 3، 4، 5، 8، 11، 12** خضراء.
- [ ] أول طلب من الحاوية الدخيلة في وضع `guarded` يُمنع بسبب `UNTRUSTED_SOURCE`.
- [ ] `guard` متصل بـ `guard_internal` فقط، و`dashboard` `healthy` على `8501`.
- [ ] `guard/anomaly/models/baselines.json` جاهز لتسليمه إلى `P3-D`.
- [ ] تحديث [`docs/GATES.md`](../../GATES.md).
