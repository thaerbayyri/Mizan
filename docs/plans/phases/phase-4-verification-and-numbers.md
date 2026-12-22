# المرحلة 4 · التحقق الكامل والأرقام (`Phase 4` · Gate `G4`)

> **الهدف:** إنتاج الأرقام الحقيقية القابلة لإعادة الإنتاج (`results/metrics.md`)، محاولة كسر الحارس (`docs/RED_TEAM.md`)، قياس الأداء بـ Locust، إنهاء لوحة المراقبة، توحيد الأرقام، إكمال التوثيق، والتأكد من التشغيل من الصفر بدون إنترنت.
> **المرجع:** [`docs/BUILD_SEQUENCE.md`](../../BUILD_SEQUENCE.md) · **السجل:** [`docs/GATES.md`](../../GATES.md) · **الدليل:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md)
> **الحالة الحالية:** `PENDING` (تبدأ بعد إغلاق `G3`)

---

## 1. المتطلبات المسبقة قبل الإطلاق

- [ ] **Gate `G3` = `PASS`** في [`docs/GATES.md`](../../GATES.md).
- [ ] كل السيناريوهات الـ 12 خضراء، و`results/baseline.json` من `P2-A` محفوظ.

---

## 2. موجات إطلاق الوكلاء (Spawn Waves)

```mermaid
flowchart LR
    G3["Gate G3 PASS"] --> W1
    subgraph W1["Wave 1 — متوازية (ما عدا مراجعة P4-A ثم P4-E)"]
        A["P4-A · SEC-4 (guarded attack + metrics.md)"]
        B["P4-B · SEC-4 (red team + RED_TEAM.md)"]
        C["P4-C · SEC-3 (Locust bench)"]
        D["P4-D · AI-1 (dashboard final)"]
        F["P4-F · SEC-1 + SEC-2 (docs)"]
        G["P4-G · AI-2 (clean-machine offline run)"]
    end
    A --> E["Wave 2: P4-E · AI-3 (numbers consistency)"]
    W1 --> Gate["Gate G4 (docs/GATES.md)"]
    E --> Gate
```

### جدول المهام

| الموجة | المهمة | العنوان | الدور | الفرع | يعتمد على | ملف البرومبت |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `P4-A` | الهجوم مع الحارس وتقرير `results/metrics.md` | [`SEC-4`](../roles/role-sec4-lead-integration.md) | `sec4/report` | `G3` | [`P4-A`](../../../plan/tasks/phase4/P4-A_SEC-4_guarded-report.md) |
| 1 | `P4-B` | محاولات كسر الحارس (`tests/redteam/`, `docs/RED_TEAM.md`) | [`SEC-4`](../roles/role-sec4-lead-integration.md) | `sec4/red-team` | `G3` | [`P4-B`](../../../plan/tasks/phase4/P4-B_SEC-4_red-team.md) |
| 1 | `P4-C` | قياس الأداء بـ Locust (`bench.py`) | [`SEC-3`](../roles/role-sec3-containment.md) | `sec3/bench` | `G3` | [`P4-C`](../../../plan/tasks/phase4/P4-C_SEC-3_bench.md) |
| 1 | `P4-D` | إكمال لوحة المراقبة النهائية (RTL + تجميد/إعادة تشغيل + تدقيق) | [`AI-1`](../roles/role-ai1-data-dashboard.md) | `ai1/dashboard-final` | `P2-J`, `P2-F`, `P3-D` | [`P4-D`](../../../plan/tasks/phase4/P4-D_AI-1_dashboard-final.md) |
| 1 | `P4-F` | التوثيق (`ARCHITECTURE.md`, `DECISIONS.md`, أقسام `README.md`) | [`SEC-1`](../roles/role-sec1-provenance.md) + [`SEC-2`](../roles/role-sec2-state-machine.md) | `sec1/docs` ثم `sec2/docs` | `G3` | [`P4-F`](../../../plan/tasks/phase4/P4-F_SEC-1_docs.md) |
| 1 | `P4-G` | التشغيل من الصفر بدون إنترنت (`clean_run.sh`, `OFFLINE.md`) | [`AI-2`](../roles/role-ai2-markov.md) | `ai2/clean-run` | `G3` | [`P4-G`](../../../plan/tasks/phase4/P4-G_AI-2_clean-run.md) |
| 2 | `P4-E` | اختبار اتساق الأرقام بين التقارير | [`AI-3`](../roles/role-ai3-iforest-eval.md) | `ai3/numbers` | `P4-A` | [`P4-E`](../../../plan/tasks/phase4/P4-E_AI-3_numbers-consistency.md) |

---

## 3. قواعد الصدق والجودة في Phase 4

- **لا أرقام مكتوبة باليد:** كل رقم في `results/metrics.md` و`results/ai_eval.md` والشرائح يجب أن يكون ناتج سكربت قابل لإعادة التشغيل.
- **الشفافية الكاملة:** إذا لم يتحقق أحد الأهداف الأربعة (`< 1%`, `< 5s`, `< 0.5%`, `< 50ms`)، يُسجَّل الرقم الحقيقي بصراحة مع سبب ذلك وذكر أن البيانات محاكاة.
- **تقسيم `P4-F` في الوضع الفردي:** شغّل وكيل `SEC-1` أولاً (`docs/ARCHITECTURE.md` + قرارات provenance/mTLS في `DECISIONS.md`)، ثم وكيل `SEC-2` (قرارات التوقيع وآلة الحالات والسياسات + قسم "How to change policy" في `README.md`).
- **ملاحظة Windows لـ `P4-G`:** `scripts/clean_run.sh` يعمل عبر Git Bash / WSL؛ وثّق بديل PowerShell داخل `docs/OFFLINE.md`.
- **أهداف `Makefile`:** `bench` (`SEC-3`) و`prefetch` (`AI-2` موجود بالفعل مبدئياً) و`report`/`guarded` (`SEC-4`) — تُدمج عبر `thaer` بدون تعديل متزامن.

---

## 4. أوامر التحقق وإغلاق بوابة `G4`

```powershell
# PowerShell
python scripts/run_guarded.py
python scripts/report.py
python scripts/bench.py
python -P -m pytest tests/redteam/
python -P -m pytest tests/unit/test_numbers_consistency.py
python scripts/verify_audit.py
python -m ruff check . && python -m ruff format --check .
bash scripts/clean_run.sh
```

**معايير إغلاق `G4`:**
- [ ] `results/metrics.md` يحتوي جدول السيناريوهات الـ 12 والمقاييس الأربعة بأرقام حقيقية.
- [ ] كل محاولات `docs/RED_TEAM.md` موثّقة بنتيجتها (نجحت/فشلت + الإصلاح إن لزم).
- [ ] `test_numbers_consistency.py` أخضر.
- [ ] `ARCHITECTURE.md` و`DECISIONS.md` و`OFFLINE.md` وأقسام `README.md` كاملة.
- [ ] التشغيل النظيف بدون إنترنت ناجح ومسجل في [`docs/GATES.md`](../../GATES.md).
