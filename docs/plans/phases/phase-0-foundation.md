# المرحلة 0 · الأساس المشترك (`Phase 0` · Gate `G0`)

> **الهدف:** إغلاق الأساس المشترك (السياسات، الشهادات، مفاتيح التوقيع، مخطط DB، البيانات الأساسية، عينة الأحداث اليدوية، وواجهة الشذوذ) حتى تعمل كل وكلاء المرحلة 1 بالتوازي دون تعطّل.
> **المرجع:** [`docs/BUILD_SEQUENCE.md`](../../BUILD_SEQUENCE.md) · **السجل:** [`docs/GATES.md`](../../GATES.md) · **الدليل:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md)
> **الحالة الحالية:** `IN_PROGRESS` (`P0-A` و`P0-B` منجزان في `main` @ `09fd427`)

---

## 1. المتطلبات المسبقة قبل الإطلاق

- [x] `P0-A` · هيكل المستودع وDocker placeholders في `main`.
- [x] `P0-B` · `docs/CONTRACTS.md` و`bank/common/contracts.py` في `main`.
- [ ] Docker Desktop يعمل + `.env` منسوخ من `.env.example` + `.venv` مثبّت (`pip install -e ".[dev]"`).
- [ ] **قرار سريع من `thaer` قبل Wave 1:** اعتماد أو تأجيل إضافة رموز الأسباب الأربعة (`UNAUTHORIZED_EMITTER`, `DUAL_APPROVAL_MISSING`, `CHAIN_MISMATCH`, `OP_NOT_ALLOWED`) عند الوصول إلى `P2-E`.

---

## 2. موجات إطلاق الوكلاء (Spawn Waves)

```mermaid
flowchart LR
    Pre["Pre-wave: SEC-4 (guard/policies.yaml)"] --> W1
    subgraph W1["Wave 1 — 6 وكلاء متوازيين (صفر تداخل ملفات!)"]
        C["P0-C · SEC-1 (certs)"]
        D["P0-D · SEC-2 (signing & keys)"]
        E["P0-E · SEC-3 (db schema)"]
        F["P0-F · AI-1 (seed data)"]
        G["P0-G · AI-2 (sample fixtures)"]
        H["P0-H · AI-3 (anomaly interface)"]
    end
    W1 --> Gate["Gate G0 (docs/GATES.md)"]
```

### Pre-wave (سريع — 5 دقائق)
- **`SEC-4`:** إنشاء الملف المفقود `guard/policies.yaml` حرفياً من [`docs/SPEC.md`](../../SPEC.md) §5.10 (ملاحظة: `AGENTS.md` كان يفترض وجوده لكنه غير موجود فعلياً على القرص).
  - تحقّق: `python -P -m pytest tests/unit/test_contracts.py` وتأكيد أن fixture `policy` في `tests/conftest.py` لم يعد يتخطى الاختبار.

### Wave 1 (متوازية تماماً — يمكن تشغيل 2 إلى 6 وكلاء معاً بـ `git worktree`)
لا يوجد أي ملف مشترك بين هذه المهام الست، لذلك يمكن دمجها بأي ترتيب.

| المهمة | العنوان | الدور | الفرع | يعتمد على | ملف البرومبت | الحالة |
| --- | --- | --- | --- | --- | --- | --- |
| `P0-A` | هيكل المستودع (M0) | [`SEC-4`](../roles/role-sec4-lead-integration.md) | `main` | لا شيء | [`P0-A`](../../../plan/tasks/phase0/P0-A_SEC-4_repo-skeleton.md) | ✅ منجز |
| `P0-B` | العقود المشتركة | [`SEC-4`](../roles/role-sec4-lead-integration.md) | `sec4/contracts` | `P0-A` | [`P0-B`](../../../plan/tasks/phase0/P0-B_SEC-4_contracts.md) | ✅ منجز |
| `P0-C` | الشهادات المحلية (`gen_certs.sh`) | [`SEC-1`](../roles/role-sec1-provenance.md) | `sec1/certs` | `P0-A` | [`P0-C`](../../../plan/tasks/phase0/P0-C_SEC-1_certs.md) | ⏳ جاهز |
| `P0-D` | التوقيع والمفاتيح (Ed25519) | [`SEC-2`](../roles/role-sec2-state-machine.md) | `sec2/signing` | `P0-B` | [`P0-D`](../../../plan/tasks/phase0/P0-D_SEC-2_signing-keys.md) | ⏳ جاهز |
| `P0-E` | مخطط قاعدة البيانات (`init.sql`, `roles.sql`) | [`SEC-3`](../roles/role-sec3-containment.md) | `sec3/schema` | `P0-A` | [`P0-E`](../../../plan/tasks/phase0/P0-E_SEC-3_db-schema.md) | ⏳ جاهز |
| `P0-F` | البيانات الأساسية للبنك (`seed_data.py`) | [`AI-1`](../roles/role-ai1-data-dashboard.md) | `ai1/seed` | `P0-B` | [`P0-F`](../../../plan/tasks/phase0/P0-F_AI-1_seed-data.md) | ⏳ جاهز |
| `P0-G` | عينة الأحداث اليدوية | [`AI-2`](../roles/role-ai2-markov.md) | `ai2/fixtures` | `P0-B` | [`P0-G`](../../../plan/tasks/phase0/P0-G_AI-2_sample-fixtures.md) | ⏳ جاهز |
| `P0-H` | واجهة النموذج و`stub.py` | [`AI-3`](../roles/role-ai3-iforest-eval.md) | `ai3/interface` | `P0-B` | [`P0-H`](../../../plan/tasks/phase0/P0-H_AI-3_anomaly-interface.md) | ⏳ جاهز |

---

## 3. الملفات المشتركة والمخاطر في Phase 0

- **`infra/secrets/`** (gitignored): يكتب فيه `P0-C` الشهادات و`P0-D` المفاتيح الخاصة؛ أما `infra/keys/registry.json` فيحتوي المفاتيح العامة فقط.
- **ملاحظة Windows:** السكربت `infra/certs/gen_certs.sh` يحتاج `bash` (Git Bash أو WSL) و`openssl`.
- **ملاحظة Postgres:** بعد دمج `P0-E` (`infra/sql/init.sql`)، يتطلب تطبيق المخطط على volume قديم إعادة تهيئة **بموافقة `thaer` الصريحة فقط** (`docker compose down -v` ثم `up`).
- **الأولوية للمسار الحرج:** ابدأ بـ **`P0-F`** و**`P0-D`** و**`P0-E`** أولاً إن كنت ستشغّل الوكلاء بالتتابع.

---

## 4. ترتيب الدمج الموصى به

1. Pre-wave: `guard/policies.yaml` (`SEC-4`).
2. `P0-D` (`SEC-2`) + `P0-E` (`SEC-3`) + `P0-F` (`AI-1`) (تفك حظر المرحلة 1 كاملة).
3. `P0-C` (`SEC-1`) + `P0-G` (`AI-2`) + `P0-H` (`AI-3`).

---

## 5. أوامر التحقق وإغلاق بوابة `G0`

```powershell
# PowerShell (من جذر المستودع)
Test-Path guard/policies.yaml
bash infra/certs/gen_certs.sh
python infra/keys/gen_keys.py
python -m ruff check .
python -m ruff format --check .
python -P -m pytest -m "not integration"
python -P -m pytest -m integration tests/integration/test_schema.py
```

**معايير إغلاق `G0` (سجّلها في [`docs/GATES.md`](../../GATES.md)):**
- [ ] `guard/policies.yaml` موجود ومطابق لـ `SPEC.md` §5.10.
- [ ] جميع اختبارات الوحدات لـ `P0-C`…`P0-H` خضراء مع `ruff` نظيف.
- [ ] `infra/keys/registry.json` والشهادات في `infra/secrets/certs/` تم توليدها بدون رفع أي سر إلى git (`git status` لا يظهر `infra/secrets/`).
- [ ] `test_schema.py` أخضر على Postgres.
