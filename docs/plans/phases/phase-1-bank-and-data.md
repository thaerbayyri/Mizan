# المرحلة 1 · البنك الوهمي والبيانات (`Phase 1` · Gate `G1`)

> **الهدف:** تشغيل بنك وهمي كامل يمرّر دفعة من `CREATED` إلى `SETTLED` في وضع `legacy`، وبناء سجل التدقيق المتسلسل، وقاطع الدائرة الثابت، ومولّد 14 يوماً (`data/sim/*.parquet`)، والنسخ الأولى من `Markov` و`IsolationForest`.
> **المرجع:** [`docs/BUILD_SEQUENCE.md`](../../BUILD_SEQUENCE.md) · **السجل:** [`docs/GATES.md`](../../GATES.md) · **الدليل:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md)
> **الحالة الحالية:** `PENDING` (تبدأ بعد إغلاق `G0`)

---

## 1. المتطلبات المسبقة قبل الإطلاق

- [ ] **Gate `G0` = `PASS`** في [`docs/GATES.md`](../../GATES.md).
- [ ] `infra/secrets/certs/` و`infra/keys/registry.json` مولَّدة محلياً.
- [ ] Postgres مهيأ بمخطط `P0-E` (`init.sql`, `roles.sql`).

---

## 2. موجات إطلاق الوكلاء (Spawn Waves)

```mermaid
flowchart LR
    G0["Gate G0 PASS"] --> W1
    subgraph W1["Wave 1 — متوازية (أعلى أولوية: P1-F و P1-A)"]
        A["P1-A · SEC-4 (bank core + recorder)"]
        C["P1-C · SEC-1 (signer legacy)"]
        D["P1-D · SEC-3 (audit log)"]
        E["P1-E · SEC-3 (breaker static)"]
        F["P1-F · AI-1 (14-day generator) CRITICAL"]
        G["P1-G · AI-2 (tokens + markov v1)"]
        H["P1-H · AI-3 (features + iforest v1)"]
    end
    A --> B["Wave 2: P1-B · SEC-2 (payroll + emitters)"]
    W1 --> Gate["Gate G1 (docs/GATES.md)"]
    B --> Gate
```

> **تنبيه تزامن `docker-compose.yml`:** كلا المهمتين `P1-A` (`SEC-4`) و`P1-C` (`SEC-1`) تعدّلان مدخل خدمتهما فقط في `docker-compose.yml`. لا تشغّلهما في نفس اللحظة على نفس الملف — إمّا ادمج `P1-A` ثم `P1-C`، أو اجعل `P1-C` يرسل طلب تعديل لمدخل `signer_gateway` ليطبّقه `thaer` عند الدمج.

### جدول المهام

| الموجة | المهمة | العنوان | الدور | الفرع | يعتمد على | ملف البرومبت |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `P1-F` ⚠️ | مولّد الأيام المحاكاة (14 يوماً) — **المسار الحرج** | [`AI-1`](../roles/role-ai1-data-dashboard.md) | `ai1/generator` | `P0-F` | [`P1-F`](../../../plan/tasks/phase1/P1-F_AI-1_offline-generator.md) |
| 1 | `P1-A` | خدمات البنك ومسجّل الأحداث (`payments`, `approvals`, `limits`, `recorder`) | [`SEC-4`](../roles/role-sec4-lead-integration.md) | `sec4/bank` | `G0` (`P0-D`, `P0-E`) | [`P1-A`](../../../plan/tasks/phase1/P1-A_SEC-4_bank-services.md) |
| 1 | `P1-C` | بوابة التوقيع بالوضع القديم (`legacy`) | [`SEC-1`](../roles/role-sec1-provenance.md) | `sec1/signer-legacy` | `P0-C`, `P0-D`, `P0-E` | [`P1-C`](../../../plan/tasks/phase1/P1-C_SEC-1_signer-legacy.md) |
| 1 | `P1-D` | سجل التدقيق المتسلسل و`verify_audit.py` | [`SEC-3`](../roles/role-sec3-containment.md) | `sec3/audit` | `P0-E` | [`P1-D`](../../../plan/tasks/phase1/P1-D_SEC-3_audit-log.md) |
| 1 | `P1-E` | قاطع الدائرة بالحدود الثابتة | [`SEC-3`](../roles/role-sec3-containment.md) | `sec3/breaker` | `G0` | [`P1-E`](../../../plan/tasks/phase1/P1-E_SEC-3_breaker-static.md) |
| 1 | `P1-G` | رموز الأحداث ونسخة Markov الأولى | [`AI-2`](../roles/role-ai2-markov.md) | `ai2/markov` | `P0-G` | [`P1-G`](../../../plan/tasks/phase1/P1-G_AI-2_markov-v1.md) |
| 1 | `P1-H` | الخصائص ونسخة IsolationForest الأولى | [`AI-3`](../roles/role-ai3-iforest-eval.md) | `ai3/iforest` | `P0-G`, `P0-H` | [`P1-H`](../../../plan/tasks/phase1/P1-H_AI-3_iforest-v1.md) |
| 2 | `P1-B` | خدمة الرواتب ومراجعة المرسلين | [`SEC-2`](../roles/role-sec2-state-machine.md) | `sec2/payroll` | `P1-A` (`service_base.py`) | [`P1-B`](../../../plan/tasks/phase1/P1-B_SEC-2_payroll-emitters.md) |

*(يمكن تشغيل `P1-D` و`P1-E` بالتوازي لأن ملفاتهما منفصلة تماماً: `audit_log.py` مقابل `circuit_breaker.py`.)*

---

## 3. التسليمات الحرجة داخل المرحلة

- **`P1-F` → `P2-G` و`P2-H`:** ملفات `data/sim/day_01.parquet` إلى `day_14.parquet` و`data/sim/meta.json` بالضبط حسب [`docs/CONTRACTS.md`](../../CONTRACTS.md) §2 (اليوم 1–12 للتدريب، 13 لمعايرة العتبات، 14 للاختبار المحجوز).
- **`P1-A` (`bank/common/service_base.py`) → `P1-B`:** مصنع FastAPI لتحميل المفتاح الخاص و`/health` والسجلات JSON المهيكلة.
- **`P1-D` و`P1-E` → `P2-E`:** جاهزية `audit_log.append` و`circuit_breaker.check_and_record` قبل بناء واجهة الحارس.

---

## 4. المخاطر والملاحظات

- **`P1-F` أطول مهمة في المرحلة:** أطلقها مبكراً في Wave 1؛ يجب أن تنهي توليد 14 يوماً في أقل من 5 دقائق وتكون حتمية بـ `--seed 42`.
- **`approvals_svc` لا يفرض Maker/Checker بنفسه** (عمداً — الحارس هو من يمسك المخالفة في السيناريو 3).
- **`signer_gateway` (`legacy`)** يقبل أي طلب صحيح التشفير ليُثبت خط أساس الهجوم في المرحلة 2.
- **مخطط `docker-compose.yml`:** عند دمج `P1-A`, `P1-C`, `P1-B` تأكد أن كل خدمة ما زالت تستمع على المنفذ الداخلي `8000` و`/health` يرجع 200.

---

## 5. أوامر التحقق وإغلاق بوابة `G1`

```powershell
# PowerShell
python simulator/offline_generator.py --days 14 --seed 42
python -m ruff check . && python -m ruff format --check .
python -P -m pytest -m "not integration"
docker compose up -d --build
docker compose ps
python -P -m pytest -m integration tests/integration/test_e2e_payment.py tests/integration/test_signer_legacy.py tests/integration/test_payroll.py
```

**معايير إغلاق `G1`:**
- [ ] دفعة كاملة تمر `CREATED → VALIDATED → APPROVED → LIMIT_CHECKED → SIGNED → SETTLED` في وضع `legacy` وتُحفظ في Postgres.
- [ ] `data/sim/day_01..14.parquet` و`meta.json` موجودة وخالية من مخالفات الترتيب أو maker/checker.
- [ ] السيناريو `12` (`test_12_audit_tamper.py`) و`verify_audit.py` يعملان ويكتشفان أي تعديل.
- [ ] `markov.py` v1 و`features.py` + `iforest.py` v1 خضراء باختبارات الوحدات.
- [ ] تحديث [`docs/GATES.md`](../../GATES.md).
