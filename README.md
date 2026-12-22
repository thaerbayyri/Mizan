# Mizan · حارس تسلسل العمليات (Flow Guard)

خدمة مستقلة تقف أمام بوابة التوقيع أو التسوية في البنك، ولا تسمح بتنفيذ أي عملية مالية إلا إذا مرّت بكل خطواتها المشروعة بالترتيب الصحيح، ومن مصدر موثوق، وضمن حدود سرعة معقولة.

الفكرة مستوحاة من سرقة Binance في 29 تشرين الأول 2026، حيث لم يسرق المهاجم المفاتيح بل جعل نظام التوقيع يوقّع طلبات لم تمر بمسار الموافقات. وهي نفس نمط سرقة بنك بنغلاديش 2016.

> المشروع نموذج أولي (prototype) يعمل محلياً بأمر `docker compose`، ببيانات محاكاة فقط ودون إنترنت أثناء العرض.

---

## البدء السريع (Quickstart)

> **الدليل الكامل للتثبيت وDocker وحل المشكلات: [`docs/SETUP.md`](docs/SETUP.md).** اقرأه قبل أول تشغيل.

```bash
cp .env.example .env     # local-only settings
make setup               # creates infra/secrets, runs cert/key scripts when present
make up                  # redis + postgres (more services are added per phase)
make test                # pytest -m "not integration"
make lint                # ruff check + format check
```

### Docker

```bash
make up          # build images and start the full stack (13 services, all healthy)
make ps          # status of every container
make attack-up   # start the rogue container (profile attack)
make down        # stop everything (volumes are kept)
```

| Service | URL from the host |
| --- | --- |
| payments_svc | http://localhost:8001/health |
| guard (via guard_nginx) | http://localhost:8443/health |
| dashboard | http://localhost:8501/health |
| redis / postgres | localhost:6379 / localhost:5432 |

Every app currently answers `/health` from a placeholder; owners replace it with the real service. The guard is reachable only through `guard_nginx`.

Requires Python 3.11 and Docker. Install dev deps with `pip install -e ".[dev]"`.

---

## 1. خطة المشروع

### الأسئلة الأربعة التي يسألها الحارس

1. هل مرّت العملية بكل خطواتها بالترتيب الصحيح؟
2. هل جاء الطلب من خدمة معروفة ومن نسخة كود معتمدة؟
3. هل السرعة والحجم ضمن الطبيعي؟
4. هل يبدو هذا التسلسل مألوفاً مقارنةً بالماضي؟

إجابة واحدة ب«لا» تكفي للمنع أو الإحالة للمراجعة. القرارات الممكنة: **سماح**، **تعليق للمراجعة**، **منع**، **تجميد** القناة.

### الضوابط الستة

| # | الضابط | الوصف |
| --- | --- | --- |
| 1 | آلة الحالات | CREATED → VALIDATED → APPROVED → LIMIT_CHECKED → SIGN_REQUESTED → SIGNED → SETTLED، مع Maker/Checker ومنع التوقيع المكرر |
| 2 | التحقق من المصدر | هوية الخدمة بـ mTLS + بصمة الحاوية (image digest) + عمليات مسموحة لكل خدمة |
| 3 | قاطع الدائرة | نوافذ متحركة للعدد والمبلغ لكل حساب وقناة، وتجميد تدريجي |
| 4 | العمليات الحساسة | منح صلاحيات، تغيير حدود، مستفيد جديد بمبلغ كبير: مراجعة بشرية دائماً |
| 5 | الذكاء الاصطناعي | Markov للتسلسلات + Isolation Forest للسلوك. يرفع الخطورة ولا يمنع وحده |
| 6 | سجل تدقيق | سجل متسلسل بالـ hash، أي تعديل أو حذف يكسر السلسلة |

### التقنيات

Python 3.11 + FastAPI · Redis Streams · PostgreSQL/SQLite · mTLS + Ed25519 · scikit-learn + numpy · Streamlit · pytest + Locust · Docker Compose.

### مراحل التنفيذ والبوابات

| المرحلة | الهدف | الموعد | البوابة |
| --- | --- | --- | --- |
| 0 | الأساس المشترك: هيكل المستودع، العقود، الشهادات، المفاتيح، المخطط، البيانات الأساسية | 21 تشرين الثاني 08:30–12:00 | G0 |
| 1 | البنك الوهمي والبيانات: الخدمات، التوقيع القديم، سجل التدقيق، المولّد، النسخ الأولى من النماذج | 21 تشرين الثاني 12:00–22:00 | G1 |
| 2 | الهجوم والحارس الحتمي: الحاوية الدخيلة، آلة الحالات، mTLS، واجهة `/authorize`، تدريب النماذج | 21 ليلاً حتى 22 تشرين الثاني 14:00 | G2 |
| 3 | دمج الذكاء الاصطناعي: Markov النهائي، ضبط العتبة، الحدود الديناميكية، مراجعة الدمج | 22 تشرين الثاني 14:00–23:00 | G3 |
| 4 | التحقق الكامل والأرقام: الهجوم مع الحارس، محاولات الكسر، Locust، اللوحة، التوثيق، التشغيل من الصفر | 23 تشرين الثاني | G4 |
| 5 | العرض: نص العرض، أمر `make demo`، الفيديو الاحتياطي | 24 تشرين الثاني | — |

المرحلة الثانية (التحسين) 29–30 تشرين الثاني: تكييف السياسات، وإضافات اختيارية (Cosign، OPA، شرح القرارات بنموذج لغوي).

### معايير النجاح

12 سيناريو مؤتمتاً بـ pytest (من هجوم Binance حتى كسر سجل التدقيق)، والمقاييس المقترحة:

| المقياس | الهدف |
| --- | --- |
| المبلغ المسروق قبل الإيقاف | أقل من 1% مما يُسرق بدون الحارس |
| زمن الاكتشاف | أقل من 5 ثوانٍ |
| الإنذارات الكاذبة في يوم طبيعي | أقل من 0.5% |
| التأخير المضاف (p95 لـ `/authorize`) | أقل من 50 مللي ثانية |

### حدود الفكرة

- لا يمنع الاختراق الأول، بل يحوّله من كارثة إلى حادث محدود.
- تواطؤ المنشئ والموافق معاً يمر منطقياً، ولا يبقى إلا النموذج وقاطع الدائرة.
- الحارس هدف ثمين، فيعمل بهوية وصلاحيات منفصلة ولا يملك مفاتيح التوقيع.

---

## 2. هيكل الملفات

### هيكل الكود المستهدف

```text
flow-guard/
├── bank/                  # البنك الوهمي (payments, approvals, limits, payroll, signer_gateway)
├── guard/                 # الحارس (api, state_machine, provenance, circuit_breaker,
│   │                      #         sensitive_ops, audit_log, policies.yaml)
│   └── anomaly/           # Markov + Isolation Forest
├── simulator/             # normal_day.py + attacks/
├── dashboard/app.py       # Streamlit
├── tests/
├── docker-compose.yml
└── README.md
```

### محتويات هذا المستودع

```text
Mizan/
├── README.md, AGENTS.md, CLAUDE.md                    # نظرة عامة وتعليمات الوكلاء
├── plan/                                              # الخطة والمهام
│   ├── خطة مشروع حارس تسلسل العمليات.md / .docx       # الخطة الكاملة (الفكرة، المعمارية، السيناريوهات، العرض)
│   └── tasks/                                         # المهام والبرومبتات
│       ├── README.md                                  # فهرس المهام حسب العضو وحسب المرحلة
│       ├── حارس تسلسل العمليات توزيع المهام التفصيلي.md  # توزيع المهام على الأعضاء مع التسليمات والمواعيد
│       ├── حارس تسلسل العمليات برومبتات وكلاء البرمجة لكل مرحلة وعضو.md   # كل البرومبتات في ملف واحد
│       ├── flow-guard-claude-code-prompt.md           # البرومبت الأساسي للمشروع لوكيل البرمجة
│       ├── flow-guard-tasks.zip                       # نسخة مضغوطة من مجلد المهام
│       ├── phase0/   P0-A … P0-H                      # الأساس المشترك
│       ├── phase1/   P1-A … P1-H                      # البنك الوهمي والبيانات
│       ├── phase2/   P2-A … P2-J                      # الهجوم والحارس الحتمي
│       ├── phase3/   P3-A … P3-F                      # دمج الذكاء الاصطناعي
│       ├── phase4/   P4-A … P4-G                      # التحقق والأرقام
│       └── phase5/   P5-A … P5-B                      # العرض
├── docs/                                              # SPEC, CONTRACTS, TEAM_TASKS, BUILD_SEQUENCE
└── bank/ guard/ simulator/ infra/ scripts/ dashboard/ tests/   # الكود
├── docs/                                              # SPEC, CONTRACTS, TEAM_TASKS, BUILD_SEQUENCE
└── bank/ guard/ simulator/ infra/ scripts/ dashboard/ tests/   # الكود
```

### بنية ملف المهمة (برومبت الفريق)

اسم الملف: `P{مرحلة}-{حرف}_{العضو}_{اسم-المهمة}.md`، مثل `P2-E_SEC-4_guard-api-decision.md`. يحتوي كل ملف على:

1. العنوان والعضو المسؤول.
2. ما يجب أن يجهز قبل البدء (الاعتماديات).
3. خطوات التنفيذ.
4. البرومبت كاملاً جاهزاً للصق في وكيل البرمجة (Claude Code).
5. أوامر التحقق.
6. من ينتظر هذه المهمة.

**قاعدة العمل:** نفّذ مهامك بالترتيب المكتوب تحت اسمك، ولا تبدأ مهمة قبل أن تُدمج المهام التي تعتمد عليها في `main`. الفهرس الكامل في [`plan/tasks/README.md`](tasks/README.md).

---

## 3. أدوار الفريق

سبعة مسارات، لكل مسار جزء مستقل من الكود حتى يعمل الجميع بالتوازي.

| العضو | الدور | المسؤولية | المهام |
| --- | --- | --- | --- |
| **SEC-4** · thaer (ثائر) | قائد الفريق، الفريق الأحمر والتكامل | هيكل المستودع والعقود، خدمات البنك، سيناريوهات الهجوم، واجهة `/authorize` ومنطق القرار، مراجعة الدمج، محاولات كسر الحارس، نص العرض و`make demo` | P0-A, P0-B, P1-A, P2-A, P2-E, P3-F, P4-A, P4-B, P5-A |
| **SEC-1** · omar | المصدر والهوية | الشهادات المحلية، بوابة التوقيع (القديم والمحمي)، mTLS وإثبات المصدر، التوثيق | P0-C, P1-C, P2-C, P2-D, P4-F |
| **SEC-2** · omar | سلامة سلسلة الموافقات | التوقيع والمفاتيح (Ed25519)، خدمة الرواتب، السياسات وآلة الحالات ومنع التكرار، التوثيق | P0-D, P1-B, P2-B, P4-F |
| **SEC-3** · obaida | الاحتواء والتدقيق | مخطط قاعدة البيانات، سجل التدقيق المتسلسل، قاطع الدائرة (ثابت ثم ديناميكي)، العمليات الحساسة، قياس الأداء بـ Locust | P0-E, P1-D, P1-E, P2-F, P3-D, P4-C |
| **AI-1** · tema | البيانات والمحاكاة واللوحة | البيانات الأساسية للبنك، مولّد الأيام المحاكاة، لوحة Streamlit، بيانات هجمات السيناريوهين 6 و9، تسجيل الفيديو الاحتياطي | P0-F, P1-F, P2-J, P3-E, P4-D, P5-B |
| **AI-2** · jodi | نموذج التسلسل (Markov) | عينة الأحداث، رموز الأحداث ونسخة Markov الأولى، التدريب على البيانات الحقيقية، التسليم النهائي، التشغيل من الصفر على جهاز نظيف | P0-G, P1-G, P2-G, P3-A, P4-G |
| **AI-3** · jodi | Isolation Forest والتقييم | واجهة النموذج والنسخة الوهمية، الخصائص والنسخة الأولى، ملف الحدود الطبيعية، دمج النموذجين وضبط العتبة، تقييم السيناريوهات 6 و9 و10، توحيد الأرقام | P0-H, P1-H, P2-H, P3-B, P3-C, P4-E |

### توزيع الأشخاص ومجلدات المهام

لكل شخص مجلد `plan/<name>-tasks/` فيه `ROLE_PROMPT.md` (برومبت الدور) و`TASKS.md` (وصف المهام بالترتيب مع الفرع والاعتماديات).

| الشخص | الدور | المسارات | المجلد |
| --- | --- | --- | --- |
| thaer | الأمن السيبراني، قائد الفريق | SEC-4 | [`plan/thaer-tasks/`](plan/thaer-tasks/TASKS.md) |
| omar | الأمن السيبراني | SEC-1، SEC-2 | [`plan/omar-tasks/`](plan/omar-tasks/TASKS.md) |
| obaida | علوم الحاسوب (هندسة برمجيات) | SEC-3 | [`plan/obaida-tasks/`](plan/obaida-tasks/TASKS.md) |
| jodi | الذكاء الاصطناعي | AI-2، AI-3 | [`plan/jodi-tasks/`](plan/jodi-tasks/TASKS.md) |
| tema | علوم الحاسوب + دعم الذكاء الاصطناعي | AI-1 (+ مساعدة jodi) | [`plan/tema-tasks/`](plan/tema-tasks/TASKS.md) |

### تسليمات بين الأعضاء

| المُسلَّم | من | إلى | الموعد |
| --- | --- | --- | --- |
| `registry.json` والشهادات | SEC-1، SEC-2 | الكل | 21 تشرين الثاني ظهراً |
| `data/sim/*.parquet` | AI-1 | AI-2، AI-3 | 21 تشرين الثاني مساءً |
| الحارس مع mTLS وآلة الحالات | SEC-1، SEC-2 | SEC-4 | 22 تشرين الثاني صباحاً |
| `markov.py` | AI-2 | AI-3 | 22 تشرين الثاني ظهراً |
| `baselines.json` | AI-3 | SEC-3 | 22 تشرين الثاني ظهراً |
| `anomaly.score` الحقيقية بدل النسخة الوهمية | AI-3 | منطق الحارس | 22 تشرين الثاني مساءً |
| `ai_eval.md` | AI-3 | SEC-4 | 23 تشرين الثاني |

---

## 4. كيفية تعديل السياسات (How to change policy)

1. عدّل ملف [`guard/policies.yaml`](guard/policies.yaml) (مثلاً رفع حد الموافقة المزدوجة لـ `swift` أو إضافة عملية حساسة جديدة تحت `sensitive_ops`).
2. تحقّق من صحة الملف عبر: `python -P -m pytest tests/unit/test_policies.py`.
3. أعد تشغيل خدمة الحارس: `docker compose restart guard`.
4. **قاعدة الشخصين:** أي تغيير في السياسات أو إعادة ضبط قاطع الدائرة يجب أن يُراجَع ويُعتمد من مشغّلَين اثنين في الإنتاج.

```yaml
# مثال: إضافة عملية حساسة جديدة أو رفع حد SWIFT
dual_approval:
  swift: "100000.000"
sensitive_ops:
  - grant_permission
  - change_limit
  - add_beneficiary_high_value
```

## 5. القيود (Limitations)

- المشروع نموذج أولي يعمل ببيانات **محاكاة اصطناعية** (`seed=42`) ولا يعكس بيانات مصرفية حقيقية.
- لا يمنع الاختراق الأولي إذا كان المهاجم يمتلك تواطؤ منشئ ومعتمد معاً معاً، بل يرفع خطورته عبر نماذج الشذوذ وقاطع الدائرة.
- استخدام Redis Streams أقل متانة من وسطاء إنتاجيين مثل Kafka، ويُفضّل تثبيت `guard/policies.yaml` بوضع `:ro` في الإنتاج (موثق في [`docs/RED_TEAM.md`](docs/RED_TEAM.md)).
- في بيئة Docker Desktop على Windows، يتجاوز `p95` لـ `/authorize` عتبة `50 ms` عند التزامن بسبب عامل واحد في `uvicorn` وتشغيل `sklearn` متزامناً (موثق في [`docs/PERF.md`](docs/PERF.md)).

---

## المصادر

- [SOCRadar: How the Binance Hack (October 2026) Unfolded](https://socradar.io/blog/binance-hack-6-3b-hot-wallet-theft/)
- [BleepingComputer: Binance probes potential $5.8 billion crypto-theft hack](https://bleepingcomputer.com/news/security/binance-probes-potential-58-billion-crypto-theft-hack)
