# بطاقة دور الوكيل: `AI-1` (البيانات والمحاكاة ولوحة المراقبة والفيديو)

> **المنسّق البشري:** `thaer` · **النطاق:** بناء بيانات بنك أردني واقعية (14 يوماً)، مولّد حركة حية، بيانات هجمات السيناريوهين 6 و9، لوحة Streamlit عربية RTL، وتجهيز الفيديو الاحتياطي.
> **المرجع العام:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md) · **المصدر الأصلي:** [`plan/tema-tasks/TASKS.md`](../../../plan/tema-tasks/TASKS.md)

---

## 1. الملفات المملوكة لهذا الدور (القائمة الموحدة والمحدّثة)

**ملفات موجودة حالياً `[STUB]` أو `[DONE base]`:**
- `simulator/offline_generator.py`, `simulator/normal_day.py`, `simulator/attacks/scenarios.py`
- `dashboard/app.py`, `dashboard/Dockerfile`

**ملفات جديدة مطلوبة بموجب مهام `P*.md` `[CREATE]`:**
- `simulator/seed_data.py`, `simulator/common.py`, `simulator/distributions.py` (`P0-F`, `P1-F`)
- `dashboard/components/*.py` (`P2-J`, `P4-D`)
- `notebooks/data_check.ipynb` أو `scripts/plot_sim.py` + `docs/figures/*` (`P1-F`)
- `scripts/record_demo.md` (`P5-B`) + `docs/demo.mp4` (Git LFS أو رابط خارجي — لا ترفعه كملف خام ضخم)
- `tests/unit/test_seed.py`, `tests/unit/test_generator.py`, `tests/unit/test_scenario_generators.py`
- مخرجات محلية (gitignored): `data/seed/*.json`, `data/sim/day_01..14.parquet`, `data/sim/meta.json`

**مداخل الملفات المشتركة `[ENTRY]`:**
- `docker-compose.yml`: مدخل `dashboard` (في `P2-J` — **تحديث المنفذ من `8501:8000` إلى `8501:8501`** وhealthcheck إلى `http://localhost:8501/_stcore/health`) ومدخل `simulator` (profile `sim`).
- `Makefile`: هدف `sim` (بالتنسيق مع `thaer` / `SEC-4`).

**ممنوع لمسها `[FORBIDDEN]`:** `guard/*` (بما فيها `guard/anomaly/*` — ملك `AI-2`/`AI-3`)، `bank/*`, `infra/*`, `simulator/attacks/binance_replay.py`, `simulator/attacks/rogue/*`, `scripts/{pin_images,verify_audit,run_baseline,run_guarded,report,demo,bench}.py`.

---

## 2. تسلسل المهام بالترتيب

| المرحلة | المهمة | العنوان | الفرع | يعتمد على | ملف البرومبت |
| --- | --- | --- | --- | --- | --- |
| 0 | `P0-F` | البيانات الأساسية للبنك (`seed_data.py`) | `ai1/seed` | `P0-B` | [`P0-F`](../../../plan/tasks/phase0/P0-F_AI-1_seed-data.md) |
| 1 | `P1-F` ⚠️ | مولّد الأيام المحاكاة (14 يوماً) — **المسار الحرج!** | `ai1/generator` | `P0-F` | [`P1-F`](../../../plan/tasks/phase1/P1-F_AI-1_offline-generator.md) |
| 2 | `P2-J` | هيكل لوحة المراقبة (`dashboard v1`) | `ai1/dashboard` | `P1-A`, `P1-C` (`P2-E` لـ `/decisions`) | [`P2-J`](../../../plan/tasks/phase2/P2-J_AI-1_dashboard-v1.md) |
| 3 | `P3-E` | بيانات هجمات السيناريوهين 6 و9 | `ai1/scenario-data` | `P1-F` | [`P3-E`](../../../plan/tasks/phase3/P3-E_AI-1_scenario-data.md) |
| 4 | `P4-D` | إكمال لوحة المراقبة النهائية | `ai1/dashboard-final` | `P2-J`, `P2-F`, `P3-D` | [`P4-D`](../../../plan/tasks/phase4/P4-D_AI-1_dashboard-final.md) |
| 5 | `P5-B` | تجهيز تسجيل الفيديو الاحتياطي | `ai1/video` | `P5-A` | [`P5-B`](../../../plan/tasks/phase5/P5-B_AI-1_video.md) |

---

## 3. التسليمات والربط مع الأدوار الأخرى

- **يستلم من:** `SEC-4` (`bank/common/contracts.py`, `GET /decisions?since=`, `P5-A` demo script), `SEC-3` (endpoints قائمة المراجعة وإعادة تشغيل القاطع لـ `P4-D`).
- **يسلّم إلى:**
  - `AI-2` و`AI-3`: `data/sim/day_01..14.parquet` + `meta.json` (يفك حظر `P2-G` و`P2-H`).
  - `AI-3`: `simulator/attacks/scenarios.py` للسيناريوهين 6 و9 (يفك حظر `P3-C`).
  - `thaer`: `dashboard/` النهائية + الفيديو الاحتياطي.

---

## 4. تنبيهات خاصة بدور `AI-1`

1. **مواصفات البيانات الأساسية (`P0-F`):** 2,000 حساب، 5,000 مستفيد بـ IBAN أردني (`JO\d{2}[A-Z]{4}\d{22}`)، 60 موظفاً (30 maker، 25 checker، 5 reviewers)، كل maker يتعامل عادة مع 2–3 checkers ثابتين (أساسي لنجاح السيناريو 9)، و20 مستفيداً بعلامة `is_attacker=true` (لحساب الخسارة فقط — لا يراها الحارس).
2. **مطابقة `CONTRACTS.md` §2 حرفياً:** كل الأعمدة بدون `sig` + `is_attack` (`bool` دائماً `false` في الأيام الطبيعية)، `amount_jod` نص 3 خانات، `ts` بصيغة `datetime64[ns, UTC]`, `payload` نص JSON.
3. **الحتمية والسرعة:** `--days 14 --seed 42` ينهي العمل في أقل من 5 دقائق ويعطي نفس الناتج كل مرة، وصفر مخالفات ترتيب أو maker/checker.
4. **واجهة عربية RTL:** لوحة Streamlit بتحديث كل ثانية، عدّاد «المبلغ المسروق» و«المبلغ الذي تمت حمايته»، حالة قاطع الدائرة مع أزرار إعادة تشغيل بموظفين، قائمة المراجعة، ورأس سلسلة التدقيق (`head hash`).

---

## 5. قالب إطلاق سريع للوكيل

```text
Role: AI-1 (Seed Data, 14-Day Generator, Live Traffic, Scenario 6/9 Data, RTL Dashboard, Video)
Instructor: docs/plans/AI_AGENT_INSTRUCTOR.md
Role spec: docs/plans/roles/role-ai1-data-dashboard.md
Task: [TASK_ID] — read plan/tasks/phase[N]/[TASK_FILE].md and docs/plans/phases/phase-[N]-*.md
Branch: [BRANCH]
Follow Plan -> wait for "go" -> Implement -> Ruff & Verify -> Final Report.
```
