# المرحلة 5 · العرض الحي والفيديو الاحتياطي (`Phase 5`)

> **الهدف:** تجهيز عرض حي متماسك مدته **3 دقائق** يعمل بأمر واحد (`make demo` / `python scripts/demo.py`) مع خطة تعافٍ فورية وفيديو احتياطي مسجّل.
> **المرجع:** [`docs/BUILD_SEQUENCE.md`](../../BUILD_SEQUENCE.md) · **السجل:** [`docs/GATES.md`](../../GATES.md) · **الدليل:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md)
> **الحالة الحالية:** `PENDING` (تبدأ بعد إغلاق `G4`)

---

## 1. المتطلبات المسبقة قبل الإطلاق

- [ ] **Gate `G4` = `PASS`** في [`docs/GATES.md`](../../GATES.md).
- [ ] `results/metrics.md` و`dashboard/` نهائيان وخضراوان.
- [ ] `docker compose --profile attack build` مكتمل ومُختبر بدون إنترنت.

---

## 2. موجات إطلاق الوكلاء (Spawn Waves)

```mermaid
flowchart LR
    G4["Gate G4 PASS"] --> A["Wave 1: P5-A · SEC-4 (scripts/demo.py + docs/DEMO.md)"]
    A --> R["بروفة زمنية كاملة مرتين (thaer)"]
    R --> B["Wave 2: P5-B · AI-1 (record_demo.md + docs/demo.mp4)"]
```

| الموجة | المهمة | العنوان | الدور | الفرع | يعتمد على | ملف البرومبت |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `P5-A` | نص العرض وأمر `make demo` | [`SEC-4`](../roles/role-sec4-lead-integration.md) | `sec4/demo` | `G4` | [`P5-A`](../../../plan/tasks/phase5/P5-A_SEC-4_demo.md) |
| 2 | `P5-B` | تجهيز تسجيل الفيديو الاحتياطي | [`AI-1`](../roles/role-ai1-data-dashboard.md) | `ai1/video` | `P5-A` | [`P5-B`](../../../plan/tasks/phase5/P5-B_AI-1_video.md) |

---

## 3. قصة العرض الحي (3 دقائق — `scripts/demo.py`)

| الخطوة | ما يحدث | ما يظهر للجمهور |
| --- | --- | --- |
| 1 | تصفير الحالة (ledger/audit/breaker)، بدء حركة طبيعية، فتح اللوحة | حركة طبيعية مستقرة على `http://localhost:8501` |
| 2 | وضع `legacy`: تشغيل `binance_replay` لمدة 45 ثانية | عدّاد **«المبلغ المسروق»** يرتفع بالملايين |
| 3 | إيقاف، التحويل إلى وضع `guarded`، إعادة نفس الهجوم | أول طلب يُمنع فوراً (**«مصدر غير معتمد»**)، ثم `FREEZE` متعدد القنوات، والخسارة ~`0` |
| 4 | تشغيل `verify_audit.py` وعرض `results/metrics.md` | سلسلة التدقيق سليمة + جدول الـ 12 سيناريو والمقاييس الأربعة |

---

## 4. معايير الانتهاء للمشروع كله

- [ ] `python scripts/demo.py` (أو `make demo`) يعمل بسلاسة مرتين متتاليتين مع قياس الزمن لكل خطوة (`Ctrl-C` يوقف كل شيء بأمان).
- [ ] `docs/DEMO.md` يغطي: النص الدقيق، التوقيت، خطوات التعافي (الانتقال إلى `docs/demo.mp4`)، وأسئلة الحكّام المتوقعة مع إجاباتها من `SPEC.md`.
- [ ] الفيديو الاحتياطي مسجّل ومختبر (لا يُرفع إلى git كملف ضخم إلا بـ Git LFS أو رابط خارجي).
- [ ] `ruff check .` نظيف ولا أسرار في git.
- [ ] `thaer` جاهز لشرح كل طبقة في دقيقة واحدة!
