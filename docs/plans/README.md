# Mizan (Flow Guard) · خطة البناء الفردية (`thaer` + وكلاء الذكاء الاصطناعي)

> **نموذج التشغيل:** مطوّر بشري واحد (**`thaer`** — المنسّق والمراجع وصاحب القرار) يدير **7 أدوار لوكلاء ذكاء اصطناعي** (`SEC-4`, `SEC-1`, `SEC-2`, `SEC-3`, `AI-1`, `AI-2`, `AI-3`) عبر **6 مراحل** (`P0` → `P5`) و**40 مهمة** (`P0-A` … `P5-B`).

---

## 1. ملخص المشروع

**حارس تسلسل العمليات (Flow Guard / Mizan)** خدمة مستقلة تقف أمام بوابة التوقيع في البنك وترد على `POST /authorize` بأحد أربعة قرارات: `ALLOW | HOLD | BLOCK | FREEZE`.

**الأسئلة الأربعة:**
1. هل مرّت العملية بكل خطواتها بالترتيب الصحيح؟ (`state_machine`)
2. هل جاء الطلب من خدمة معروفة ومن نسخة حاوية معتمدة؟ (`mTLS + attestor + provenance`)
3. هل السرعة والحجم ضمن الحدود الطبيعية؟ (`circuit_breaker`)
4. هل يبدو هذا التسلسل والسلوك مألوفاً مقارنةً بالماضي؟ (`Markov + IsolationForest` — يضيف `HOLD` فقط، لا يمنع وحده أبداً)

**مقاييس النجاح المستهدفة (`results/metrics.md`):**
| المقياس | الهدف |
| --- | --- |
| المبلغ المسروق قبل الإيقاف | أقل من `1%` من خط الأساس بدون الحارس |
| زمن الاكتشاف | أقل من `5s` |
| الإنذارات الكاذبة في يوم طبيعي (`day_14`) | أقل من `0.5%` |
| التأخير المضاف (`p95` لـ `/authorize`) | أقل من `50ms` (ميزانية `anomaly.score` أقل من `10ms`) |

---

## 2. حالة المستودع الحالية (`main` @ `09fd427`)

| البند | الحالة | التفاصيل |
| --- | --- | --- |
| `P0-A` (هيكل المستودع) | ✅ منجز (باستثناء `policies.yaml`) | الشجرة الكاملة، `pyproject.toml`, `Makefile`, CI، `docker-compose.yml` مع placeholders |
| `P0-B` (العقود المجمّدة) | ✅ منجز | [`docs/CONTRACTS.md`](../CONTRACTS.md)، [`bank/common/contracts.py`](../../bank/common/contracts.py)، `tests/unit/test_contracts.py` |
| حزمة Docker المبدئية | ✅ منجز | 4 Dockerfiles، `requirements-*.txt` مثبّتة، `infra/docker/placeholder.py`، [`docs/SETUP.md`](../SETUP.md) |
| منطق الأعمال (كل الوحدات) | ⏳ stubs (سطر واحد) | `bank/`, `guard/`, `guard/anomaly/`, `simulator/`, `scripts/`, `dashboard/`, `infra/keys/gen_keys.py`, `infra/sql/init.sql`, `tests/load/locustfile.py` |
| أوامر `Makefile` العاملة | ✅ جاهز | `setup`, `env`, `build`, `prefetch`, `up`, `ps`, `attack-up`, `down`, `logs`, `test`, `test-int`, `lint`, `fmt` |
| أوامر `Makefile` غير المنفذة | ⏳ exit 1 | `train`, `sim`, `baseline`, `guarded`, `demo`, `bench`, `report`, `verify-audit` |

---

## 3. خريطة التنقل السريعة

### ملف التعليمات الموحد للوكلاء
- **[`AI_AGENT_INSTRUCTOR.md`](AI_AGENT_INSTRUCTOR.md)** — الدليل الرئيسي الجاهز للصق لأي وكيل (Claude Code, Codex, Gemini CLI, Cursor, Copilot, Antigravity).
- **[`../GATES.md`](../GATES.md)** — سجل بوابات المراحل (`G0` → `G4`).

### خطط المراحل (`phases/`)
| المرحلة | الهدف | البوابة | الموجات | الملف |
| --- | --- | --- | --- | --- |
| **Phase 0** | الأساس المشترك (`P0-A`…`P0-H`) + إنشاء `guard/policies.yaml` | G0 | Pre-wave + Wave 1 | [`phases/phase-0-foundation.md`](phases/phase-0-foundation.md) |
| **Phase 1** | البنك الوهمي والبيانات والنماذج الأولى (`P1-A`…`P1-H`) | G1 | Wave 1 → Wave 2 | [`phases/phase-1-bank-and-data.md`](phases/phase-1-bank-and-data.md) |
| **Phase 2** | الهجوم والحارس الحتمي (`P2-A`…`P2-H`, `P2-J`؛ لا يوجد `P2-I`) | G2 | Wave 1 → 2 → 3 | [`phases/phase-2-attack-and-deterministic-guard.md`](phases/phase-2-attack-and-deterministic-guard.md) |
| **Phase 3** | دمج الذكاء الاصطناعي والحدود الديناميكية (`P3-A`…`P3-F`) | G3 | Wave 1 → 2 → 3 | [`phases/phase-3-ai-integration.md`](phases/phase-3-ai-integration.md) |
| **Phase 4** | التحقق الكامل والأرقام والتشغيل النظيف (`P4-A`…`P4-G`) | G4 | Wave 1 → Wave 2 | [`phases/phase-4-verification-and-numbers.md`](phases/phase-4-verification-and-numbers.md) |
| **Phase 5** | العرض الحي والفيديو الاحتياطي (`P5-A`…`P5-B`) | — | Wave 1 → Wave 2 | [`phases/phase-5-demo.md`](phases/phase-5-demo.md) |

### بطاقات أدوار الوكلاء (`roles/`)
| الدور | المسؤولية الرئيسية | المهام | الملف |
| --- | --- | --- | --- |
| **`SEC-4`** | القائد المعماري، خدمات البنك، واجهة الحارس والقرار، الفريق الأحمر، التكامل، العرض | P0-A*, P0-B*, P1-A, P2-A, P2-E, P3-F, P4-A, P4-B, P5-A | [`roles/role-sec4-lead-integration.md`](roles/role-sec4-lead-integration.md) |
| **`SEC-1`** | الشهادات، بوابة التوقيع (قديم/محمي)، nginx mTLS، `attestor`، `provenance`، التوثيق المعماري | P0-C, P1-C, P2-C, P2-D, P4-F | [`roles/role-sec1-provenance.md`](roles/role-sec1-provenance.md) |
| **`SEC-2`** | مفاتيح Ed25519، التوقيع القانوني، الرواتب، السياسات، آلة الحالات، منع التكرار، توثيق السياسات | P0-D, P1-B, P2-B, P4-F | [`roles/role-sec2-state-machine.md`](roles/role-sec2-state-machine.md) |
| **`SEC-3`** | مخطط DB، سجل التدقيق المتسلسل، قاطع الدائرة (ثابت/ديناميكي)، العمليات الحساسة، المراجعة، Locust | P0-E, P1-D, P1-E, P2-F, P3-D, P4-C | [`roles/role-sec3-containment.md`](roles/role-sec3-containment.md) |
| **`AI-1`** | البيانات الأساسية، مولّد 14 يوماً، الحركة الحية، بيانات 6 و9، لوحة Streamlit RTL، الفيديو | P0-F, P1-F, P2-J, P3-E, P4-D, P5-B | [`roles/role-ai1-data-dashboard.md`](roles/role-ai1-data-dashboard.md) |
| **`AI-2`** | عينة الأحداث اليدوية، رموز الأحداث، نموذج Markov (v1/حقيقي/نهائي)، التشغيل النظيف | P0-G, P1-G, P2-G, P3-A, P4-G | [`roles/role-ai2-markov.md`](roles/role-ai2-markov.md) |
| **`AI-3`** | واجهة الشذوذ و`stub`، الخصائص، IsolationForest، `baselines.json`، الدمج والعتبات، التقييم وتوحيد الأرقام | P0-H, P1-H, P2-H, P3-B, P3-C, P4-E | [`roles/role-ai3-iforest-eval.md`](roles/role-ai3-iforest-eval.md) |

*(\* منجزة في `main`، مع ملاحظة إنشاء `guard/policies.yaml` قبل إغلاق `G0`.)*

---

## 4. المخطط العام والمسار الحرج

```mermaid
flowchart LR
    P0["Phase 0: Foundation (G0)"] --> P1["Phase 1: Mock Bank & Data (G1)"]
    P1 --> P2["Phase 2: Attack & Deterministic Guard (G2)"]
    P2 --> P3["Phase 3: AI Integration (G3)"]
    P3 --> P4["Phase 4: Full Verification & Numbers (G4)"]
    P4 --> P5["Phase 5: Live Demo & Video"]

    subgraph Parallel["7 AI Agent Role Lanes (thaer Orchestrates)"]
        direction TB
        S4["SEC-4: Lead / Bank / Guard API / Red Team"]
        S1["SEC-1: Certs / mTLS / Signer / Provenance"]
        S2["SEC-2: Signing / Payroll / State Machine"]
        S3["SEC-3: DB / Audit / Breaker / Locust"]
        A1["AI-1: Seed / Generator / Dashboard / Video"]
        A2["AI-2: Markov / Clean Run"]
        A3["AI-3: IForest / Baselines / Eval"]
    end
```

**المسار الحرج (Critical Path):**
```text
P0-B (done) -> P0-F (AI-1 seed) -> P1-F (AI-1 14-day parquet)
            -> P2-G (AI-2 Markov) + P2-H (AI-3 IForest & baselines)
            -> P3-A (AI-2 final) -> P3-B (AI-3 combined + thresholds)
            -> P3-C (eval) + P3-F (integration G3)
            -> P4-A (guarded report) -> P4-E (numbers consistency) -> G4
            -> P5-A (demo) -> P5-B (backup video)
```

---

## 5. كيف يشغّل `thaer` الوكلاء بالتوازي بدون تعارض

### الوضع أ: التسلسل البسيط (فرع واحد في كل مرة)
مناسب عند البدء أو في المهام الصغيرة:
```powershell
git checkout main && git pull
git checkout -b <branch>
# الصق launcher prompt من docs/plans/AI_AGENT_INSTRUCTOR.md
# راجع خطة الوكيل -> اكتب go -> راجع الاختبارات -> ادمج في main
```

### الوضع ب: التوازي الحقيقي (`git worktree` — موصى به للموجات!)
كل وكيل يعمل في مجلد معزول وفرع مستقل، فتعمل 2–4 وكلاء معاً بدون لمس ملفات بعضهم:
```powershell
git worktree add ../mizan-sec1 -b sec1/certs main
git worktree add ../mizan-sec2 -b sec2/signing main
git worktree add ../mizan-ai1  -b ai1/seed main
# بعد الدمج في main:
git worktree remove ../mizan-sec1
```

### قاعدة الملفات المشتركة (لا تعديل متزامن أبداً!)
لا تسمح لوكيلَين متزامنَين بتعديل أي ملف من القائمة التالية:
- `docker-compose.yml` (يُعدَّل مدخل خدمة واحدة فقط بالتسلسل أو عند الدمج)
- `Makefile` (تُضاف أهداف `train`, `bench`, `prefetch`, `demo` عند الدمج عبر `SEC-4` أو بموافقة `thaer`)
- `guard/reasons.py` (ملك `SEC-4`؛ باقي الأدوار تسجّل الرموز المطلوبة فقط)
- `guard/api.py` (ملك `SEC-4`؛ مثل سطر `include_router` لـ `guard/api_review.py` من `SEC-3`)
- `docs/CONTRACTS.md` و`bank/common/contracts.py` (مجمّدان — لا يُعدَّلان إلا بقرار صريح من `thaer`)

---

## 6. جدول التناقضات والنواقص المكتشفة في المستودع وحلّها

| # | المشكلة | أين وُجدت | الحل المعتمد في الوضع الفردي (`thaer`) |
| --- | --- | --- | --- |
| 1 | **`guard/policies.yaml` غير موجود** | غير موجود على القرص أو في git رغم ذكره في `AGENTS.md` و`tests/conftest.py` | أول إجراء في `Phase 0`: ينشئه `SEC-4` حرفياً من [`docs/SPEC.md`](../SPEC.md) §5.10 |
| 2 | **`docs/GATES.md` غير موجود** | مرجع في `P3-F`, `P4-F`, `P5-A` | تم إنشاؤه في [`docs/GATES.md`](../GATES.md) |
| 3 | **4 رموز أسباب خارج `CONTRACTS.md` §6** | `UNAUTHORIZED_EMITTER`, `DUAL_APPROVAL_MISSING`, `CHAIN_MISMATCH` (`P2-B`)، و`OP_NOT_ALLOWED` (`P2-C`) | القرار الموصى به لـ `thaer`: اعتماد إضافتها إلى `guard/reasons.py` وتحديث `docs/CONTRACTS.md` §6 عند `P2-E` |
| 4 | **نقص ملفات في `ROLE_PROMPT.md` القديمة** | ملفات مطلوبة في `P*.md` لم تكن مذكورة في `plan/*-tasks/ROLE_PROMPT.md` | تم توحيد القوائم الكاملة في `docs/plans/roles/*.md` |
| 5 | **تعارض مسار النماذج** | `SPEC.md` و`.gitignore` يستخدمان `guard/anomaly/models/` بينما `TEAM_TASKS.md` يذكر `models/` | اعتماد **`guard/anomaly/models/`** في كل مكان |
| 6 | **18 ملف stub مفقود** | `bank/common/{canonical,bus,db,service_base}.py`, `bank/recorder.py`, `guard/{idempotency,review,api_review,token}.py`, `guard/anomaly/{tokens,combined,evaluate,baselines,train_markov,train_iforest}.py`, `infra/certs/gen_certs.sh`, `infra/sql/roles.sql`, `simulator/{seed_data,common,distributions}.py` | موسومة `[CREATE]` داخل بطاقة كل دور حتى ينشئها الوكيل بثقة |
| 7 | **منفذ `dashboard` في Docker** | `docker-compose.yml` يستخدم `8501:8000` للـ placeholder بينما Streamlit يعمل على `8501` | مذكور صراحة في `P2-J` و`role-ai1-data-dashboard.md` لتحديث المنفذ وhealthcheck إلى `/_stcore/health` |
| 8 | **قفزة ترقيم في Phase 2** | لا توجد مهمة `P2-I` (التسلسل `P2-A`…`P2-H` ثم `P2-J`؛ الإجمالي 40 مهمة) | مذكور صراحة في `phase-2-attack-and-deterministic-guard.md` |
| 9 | **توافق Windows / PowerShell** | `gen_certs.sh` و`clean_run.sh` يتطلبان `bash` (Git Bash أو WSL)، و`make` اختياري | كل خطة توثّق أوامر PowerShell + `docker compose` المكافئة |

---

## 7. ملاحظة اختيارية لتحديث `AGENTS.md` لاحقاً

تركنا [`AGENTS.md`](../../AGENTS.md) دون تعديل في هذه الخطوة كما اتُفق. لاحقاً إن رغبت، يمكنك تحديث سطرين فيه فقط:
- استبدال إشارة "5 people covering 7 tracks" بـ "solo orchestrator (`thaer`) commanding 7 specialized AI agent roles (`docs/plans/README.md`)".
- تصحيح حالة `guard/policies.yaml` بعد إنشائها، وتوجيه الوكلاء لقراءة `docs/plans/AI_AGENT_INSTRUCTOR.md`.
