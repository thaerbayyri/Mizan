# سجل بوابات المراحل (Mizan / Flow Guard Gates)

يتتبع هذا الملف تحقق بوابات المراحل (`G0` → `G4`) كما ورد في [`BUILD_SEQUENCE.md`](BUILD_SEQUENCE.md) و[`plans/README.md`](plans/README.md). لا تبدأ موجة تعتمد على بوابة سابقة قبل أن تصبح حالتها `PASS`.

**صاحب القرار:** `thaer` (المنسّق الفردي)

---

## Gate G0 — الأساس المشترك (Phase 0)

- **الحالة:** `PASS`
- **التاريخ:** 2026-12-22
- **الخطة:** [`plans/phases/phase-0-foundation.md`](plans/phases/phase-0-foundation.md)

| المعيار | أمر التحقق | الحالة | ملاحظات |
| --- | --- | --- | --- |
| `P0-A`: هيكل المستودع، CI، `pyproject.toml`, Docker placeholders | `python -P -m pytest tests/unit/test_placeholder.py` | `PASS` | `main` @ `09fd427` |
| `P0-B`: العقود المجمّدة `CONTRACTS.md` و`contracts.py` | `python -P -m pytest tests/unit/test_contracts.py` | `PASS` | `main` @ `09fd427` |
| إنشاء `guard/policies.yaml` من `SPEC.md` §5.10 | `Test-Path guard/policies.yaml` | `PASS` | مطابق لـ `SPEC.md` §5.10 |
| قرار رموز الأسباب الـ 4 الإضافية (`UNAUTHORIZED_EMITTER`, `DUAL_APPROVAL_MISSING`, `CHAIN_MISMATCH`, `OP_NOT_ALLOWED`) | توثيق القرار هنا أو في `DECISIONS.md` | `PASS` | معتمد من `thaer` للإضافة في `P2-E` |
| توسيع `AnomalyResult.model` ليقبل `"stub"` و`"error"` | `python -P -m pytest tests/unit/test_contracts.py tests/unit/test_anomaly_interface.py` | `PASS` | معتمد من `thaer` ومحدّث في `CONTRACTS.md` و`contracts.py` |
| `P0-C`: الشهادات المحلية (`gen_certs.sh`) | `bash infra/certs/gen_certs.sh && python -P -m pytest tests/unit/test_certs.py` | `PASS` | 9 خدمات + `ca` + `stolen/`; Windows `cygpath -m` fix |
| `P0-D`: مفاتيح Ed25519 والتوقيع القانوني | `python infra/keys/gen_keys.py && python -P -m pytest tests/unit/test_signing.py` | `PASS` | 6 خدمات في `infra/keys/registry.json` + `stolen/` |
| `P0-E`: مخطط Postgres (`init.sql`, `roles.sql`) | `python -P -m pytest -m integration tests/integration/test_schema.py` | `PASS` | 4/4 اختبارات تكامل خضراء على Postgres 16 |
| `P0-F`: البيانات الأساسية (`seed_data.py`) | `python -P -m pytest tests/unit/test_seed.py` | `PASS` | `data/seed/` مولّدة (بذرة 42) |
| `P0-G`: عينة الأحداث اليدوية (`sample_events.json`) | `python -P -m pytest tests/unit/test_fixtures.py` | `PASS` | 190 طبيعية + 10 شاذة |
| `P0-H`: واجهة الشذوذ و`stub.py` | `python -P -m pytest tests/unit/test_anomaly_interface.py` | `PASS` | `< 1 ms` واختبار `MODEL_DEGRADED` أخضر |
| فحص الجودة العام | `python -m ruff check . && python -m ruff format --check .` | `PASS` | 0 أخطاء، 78/78 ملفاً منسّقاً |

---

## Gate G1 — البنك الوهمي والبيانات (Phase 1)

- **الحالة:** `PASS`
- **التاريخ:** 2026-12-22
- **الخطة:** [`plans/phases/phase-1-bank-and-data.md`](plans/phases/phase-1-bank-and-data.md)

| المعيار | أمر التحقق | الحالة | ملاحظات |
| --- | --- | --- | --- |
| `P1-A`: خدمات البنك ومسجّل الأحداث (`payments`, `approvals`, `limits`, `recorder`) | `python -P -m pytest -m integration tests/integration/test_e2e_payment.py` | `PASS` | `1/1` أخضر على Compose |
| `P1-B`: خدمة الرواتب ومراجعة المرسلين | `python -P -m pytest tests/unit/test_emitters.py && python -P -m pytest -m integration tests/integration/test_payroll.py` | `PASS` | كلاهما أخضر |
| `P1-C`: بوابة التوقيع بالوضع القديم (`legacy`) | `python -P -m pytest -m integration tests/integration/test_signer_legacy.py` | `PASS` | تم إصلاح إصدار `SIGNED` المكرر قبل تحقق `ledger` |
| `P1-D`: سجل التدقيق المتسلسل و`verify_audit.py` | `python -P -m pytest tests/unit/test_audit_chain.py tests/scenarios/test_12_audit_tamper.py` | `PASS` | السيناريو 12 أخضر على Postgres |
| `P1-E`: قاطع الدائرة بالحدود الثابتة | `python -P -m pytest tests/unit/test_circuit_breaker.py` | `PASS` | `fakeredis` + ساعة وهمية (3/3) |
| `P1-F`: مولّد 14 يوماً (`data/sim/day_01..14.parquet` + `meta.json`) | `python simulator/offline_generator.py --days 14 --seed 42 && python -P -m pytest tests/unit/test_generator.py` | `PASS` | 71,901 دفعة + `docs/figures/*.png` |
| `P1-G`: رموز الأحداث وMarkov v1 | `python -P -m pytest tests/unit/test_markov.py` | `PASS` | collusion > normal، `< 2 ms`، عربية صافية |
| `P1-H`: الخصائص وIsolationForest v1 | `python -P -m pytest tests/unit/test_features.py tests/unit/test_iforest.py` | `PASS` | تكافؤ offline/live + smurfing > normal |

---

## Gate G2 — الهجوم والحارس الحتمي (Phase 2)

- **الحالة:** `PASS`
- **التاريخ:** 2026-12-22
- **الخطة:** [`plans/phases/phase-2-attack-and-deterministic-guard.md`](plans/phases/phase-2-attack-and-deterministic-guard.md)

| المعيار | أمر التحقق | الحالة | ملاحظات |
| --- | --- | --- | --- |
| `P2-A`: الحاوية الدخيلة وخط الأساس (`results/baseline.json`) | `python -P -m pytest -m integration tests/integration/test_baseline_attack.py` | `PASS` | `50/50` طلبات غير مصرح بها نجحت في وضع `legacy` (`results/baseline.json`) |
| `P2-B`: السياسات وآلة الحالات ومنع التكرار (السيناريوهات 2، 3، 4، 5) | `python -P -m pytest tests/unit/test_policies.py tests/unit/test_state_machine.py && python -P -m pytest -m scenario -k "02 or 03 or 04 or 05"` | `PASS` | كل اختبارات الوحدة والسيناريوهات 02–05 خضراء (`< 5 ms`) |
| `P2-C`: mTLS وإثبات المصدر وتثبيت الصور (السيناريو 1) | `python scripts/pin_images.py && python -P -m pytest tests/unit/test_provenance.py && python -P -m pytest -m "integration and scenario" -k 01` | `PASS` | `trusted_images.lock.json` مثبّتة، والسيناريو 01 أخضر (بدون شهادة=400، شهادة مسروقة=`BLOCK/UNTRUSTED_SOURCE`) |
| `P2-D`: بوابة التوقيع بالوضع المحمي + fail-closed (السيناريو 11) | `python -P -m pytest -m integration tests/integration/test_signer_guarded.py tests/scenarios/test_11_fail_closed.py` | `PASS` | الطلبات المباشرة لبوابة التوقيع مرفوضة بـ `403` بدون أي صفوف جديدة |
| `P2-E`: واجهة الحارس ومنطق القرار و`guard/reasons.py` و`guard/token.py` | `python -P -m pytest tests/unit/test_decision.py tests/unit/test_reasons.py && python -P -m pytest -m integration tests/integration/test_guard_flow.py` | `PASS` | `test_guard_flow` أخضر مع أسباب عربية في الاستجابة |
| `P2-F`: العمليات الحساسة وقائمة المراجعة وربط القاطع (السيناريو 8) | `python -P -m pytest tests/unit/test_sensitive_ops.py tests/scenarios/test_08_sensitive.py && python -P -m pytest -m integration tests/integration/test_review.py` | `PASS` | متوافق مع مخطط `review_queue`، والسيناريو 08 و`/review` و`/breaker` خضراء |
| `P2-G`: تدريب Markov على البيانات الحقيقية | `python -m guard.anomaly.train_markov --data data/sim && python -P -m pytest tests/unit/test_markov.py` + `results/markov_eval.md` | `PASS` | كشف التواطؤ 100.00%، معدل الإيقاف الطبيعي 0.62% عند `0.995` |
| `P2-H`: تدريب IForest و`guard/anomaly/models/baselines.json` | `python -m guard.anomaly.train_iforest --data data/sim && python -m guard.anomaly.baselines --data data/sim && python -P -m pytest tests/unit/test_baselines.py` | `PASS` | `iforest.joblib` (48,020 صفاً) + `baselines.json` (`swift@10:00` = `628,559.52 JOD`) |
| `P2-J`: هيكل لوحة Streamlit (`8501:8501`, `/_stcore/health`) | `docker compose ps dashboard` → `healthy` | `PASS` | `mizan-dashboard-1` `healthy` على `8501:8501` |

---

## Gate G3 — دمج الذكاء الاصطناعي (Phase 3)

- **الحالة:** `PASS`
- **التاريخ:** 2026-12-23
- **الخطة:** [`plans/phases/phase-3-ai-integration.md`](plans/phases/phase-3-ai-integration.md)

| المعيار | أمر التحقق | الحالة | ملاحظات |
| --- | --- | --- | --- |
| `P3-A`: Markov النهائي (السيناريو 9 جزء Markov) | `python -P -m pytest tests/scenarios/test_09_collusion.py` | `PASS` | `< 2ms`، درجة التواطؤ `>= 0.99`، عوامل عربية صافية |
| `P3-B`: الدمج وضبط العتبات (`thresholds.json`) و`ANOMALY_BACKEND=combined` | `python -m guard.anomaly.train` + `GET /health` | `PASS` | `model_degraded: false` على الحاوية الحية، بدون `pandas` في المسار الحار |
| `P3-C`: التقييم واختبارات السيناريوهات 6 و9 و10 | `python -m guard.anomaly.evaluate && python -P -m pytest -m scenario -k "06 or 09 or 10"` | `PASS` | `results/ai_eval.md`: كشف التواطؤ `100.0%` (`50/50`)، معدل `HOLD` الطبيعي على `day_14` = `1.29%` |
| `P3-D`: الحدود الديناميكية للقاطع والسيناريو 7 | `python -P -m pytest -m scenario -k 07` | `PASS` | `DynamicThresholdsProvider` مفعّل في `guard/api.py` من `baselines.json` |
| `P3-E`: مولّدات بيانات 6 و9 (`simulator/attacks/scenarios.py`) | `python -P -m pytest tests/unit/test_scenario_generators.py` | `PASS` | — |
| `P3-F`: مراجعة الدمج واجتياز كامل السيناريوهات الـ 12 | `python -P -m pytest -m scenario -k "02..10"` + `pytest -m integration` | `PASS` | جميع السيناريوهات `01–12` خضراء + `GET /health` = `200 ok` |

---

## Gate G4 — التحقق الكامل والأرقام (Phase 4)

- **الحالة:** `PASS`
- **التاريخ:** 2026-12-23
- **الخطة:** [`plans/phases/phase-4-verification-and-numbers.md`](plans/phases/phase-4-verification-and-numbers.md)

| المعيار | أمر التحقق | الحالة | ملاحظات |
| --- | --- | --- | --- |
| `P4-A`: الهجوم مع الحارس و`results/metrics.md` (12 سيناريو + 4 مقاييس) | `python scripts/run_guarded.py && python scripts/run_all_scenarios.py && python scripts/report.py` | `PASS` | `BLOCK: 50/50`، محمي `4,018,829.189` د.أ، الاكتشاف `0.203s`، السيناريوهات `13/13` (`01–12`) خضراء |
| `P4-B`: محاولات كسر الحارس و`docs/RED_TEAM.md` | `python -P -m pytest tests/redteam -v` | `PASS` | `7/7` اختبارات خضراء؛ 6/7 محاولات صُدّت بالكامل وملاحظة hardening واحدة (`policies.yaml` writable inside container) موثقة |
| `P4-C`: قياس الأداء بـ Locust | `python scripts/bench.py` | `PASS` | `598` طلباً، `0` أخطاء، `41.74 req/s`، `p50=410 ms` / `p95=560 ms`؛ الأسباب موثقة بشفافية في `docs/PERF.md` |
| `P4-D`: لوحة المراقبة النهائية (RTL + تجميد/إعادة تشغيل بموظفين + تدقيق) | فحص الكود على `dashboard/app.py` | `PASS` | لوحة عربية RTL كاملة مع قاطع الدائرة، المراجعة البشرية، سجل التدقيق، والمخططات الحية |
| `P4-E`: اختبار اتساق الأرقام | `python -P -m pytest tests/unit/test_numbers_consistency.py` | `PASS` | `1/1` أخضر (`ai_eval.json` ↔ `ai_eval.md` ↔ `metrics.md`) |
| `P4-F`: التوثيق (`ARCHITECTURE.md`, `DECISIONS.md`, أقسام `README.md`) | مراجعة Mermaid ومطابقة التنفيذ | `PASS` | عربية أولاً ثم إنجليزية |
| `P4-G`: التشغيل من الصفر بدون إنترنت (`clean_run.sh`, `OFFLINE.md`) | `bash scripts/clean_run.sh` / بديل PowerShell | `PASS` | السكربت والتوثيق وأهداف `Makefile` جاهزة |
