# بطاقة دور الوكيل: `SEC-3` (الاحتواء والتدقيق: DB، سجل التدقيق، قاطع الدائرة، العمليات الحساسة، Locust)

> **المنسّق البشري:** `thaer` · **النطاق:** إبقاء الخسارة محدودة عند أي اختراق، وضمان سجل تدقيق غير قابل للتزوير أو التعديل الصامت (السيناريوهات 7، 8، 12) وقياس الأداء بـ Locust.
> **المرجع العام:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md) · **المصدر الأصلي:** [`plan/obaida-tasks/TASKS.md`](../../../plan/obaida-tasks/TASKS.md)

---

## 1. الملفات المملوكة لهذا الدور (القائمة الموحدة والمحدّثة)

**ملفات موجودة حالياً `[STUB]`:**
- `infra/sql/init.sql`
- `guard/audit_log.py`, `guard/circuit_breaker.py`, `guard/sensitive_ops.py`
- `scripts/verify_audit.py`
- `tests/load/locustfile.py`

**ملفات جديدة مطلوبة بموجب مهام `P*.md` `[CREATE]`:**
- `infra/sql/roles.sql` (`P0-E`)
- `guard/review.py`, `guard/api_review.py` (`P2-F` — كانت مفقودة من `ROLE_PROMPT.md` القديم!)
- `scripts/bench.py` (`P4-C`)
- `tests/integration/test_schema.py`
- `tests/unit/test_audit_chain.py`, `tests/unit/test_circuit_breaker.py`, `tests/unit/test_sensitive_ops.py`
- `tests/scenarios/test_07_multichannel.py`, `tests/scenarios/test_08_sensitive_ops.py`, `tests/scenarios/test_12_audit_tamper.py`

**مداخل الملفات المشتركة `[ENTRY]`:**
- `Makefile`: هدفا `verify-audit` و`bench` (بالتنسيق مع `thaer` / `SEC-4`).

**ممنوع لمسها `[FORBIDDEN]`:** `guard/{api,decision,reasons,token,state_machine,policies,idempotency,provenance,attestor}.py` (لربط `api_review.py` اطلب من `thaer`/`SEC-4` إضافة سطر `include_router` واحد في `guard/api.py`), `guard/anomaly/*`, `bank/*`, `infra/{certs,keys,nginx}/*`, `simulator/*`, `dashboard/*`, `docker-compose.yml`.

---

## 2. تسلسل المهام بالترتيب

| المرحلة | المهمة | العنوان | الفرع | يعتمد على | ملف البرومبت |
| --- | --- | --- | --- | --- | --- |
| 0 | `P0-E` | مخطط قاعدة البيانات (`init.sql`, `roles.sql`) | `sec3/schema` | `P0-A` | [`P0-E`](../../../plan/tasks/phase0/P0-E_SEC-3_db-schema.md) |
| 1 | `P1-D` | سجل التدقيق المتسلسل و`verify_audit.py` (S12) | `sec3/audit` | `P0-E` | [`P1-D`](../../../plan/tasks/phase1/P1-D_SEC-3_audit-log.md) |
| 1 | `P1-E` | قاطع الدائرة بالحدود الثابتة | `sec3/breaker` | `G0` | [`P1-E`](../../../plan/tasks/phase1/P1-E_SEC-3_breaker-static.md) |
| 2 | `P2-F` | العمليات الحساسة وقائمة المراجعة وربط القاطع (S08) | `sec3/sensitive-review` | `P2-E` | [`P2-F`](../../../plan/tasks/phase2/P2-F_SEC-3_sensitive-review.md) |
| 3 | `P3-D` | الحدود الديناميكية للقاطع (S07) | `sec3/dynamic-breaker` | `P2-H` (`baselines.json`) | [`P3-D`](../../../plan/tasks/phase3/P3-D_SEC-3_breaker-dynamic.md) |
| 4 | `P4-C` | قياس الأداء بـ Locust (`bench.py`) | `sec3/bench` | `G3` | [`P4-C`](../../../plan/tasks/phase4/P4-C_SEC-3_bench.md) |

*(يمكن تشغيل `P1-D` و`P1-E` بالتوازي في المرحلة 1 لأن ملفاتهما منفصلة تماماً.)*

---

## 3. التسليمات والربط مع الأدوار الأخرى

- **يستلم من:** `AI-3` (`guard/anomaly/models/baselines.json` لمهمة `P3-D`)، `SEC-4` (`guard/api.py`, `guard/decision.py`, `guard/policies.yaml`).
- **يسلّم إلى:**
  - `SEC-4` و`SEC-1` (`init.sql`, `roles.sql` بعد `G0`).
  - `SEC-4`: `audit_log.append` و`circuit_breaker` و`api_review.py` (router واحد يُركَّب في `guard/api.py`).
  - `AI-1`: endpoints المراجعة وإعادة تشغيل القاطع (لـ `P4-D`).
- **رموز الأسباب المستخدمة (كلها موجودة في `CONTRACTS.md`):**
  `VELOCITY_EXCEEDED`, `MULTI_CHANNEL_OUTFLOW`, `SENSITIVE_OP`, `NEW_OP_TYPE`, `NEW_BENEFICIARY_LARGE`, `OFF_HOURS_LARGE`.

---

## 4. تنبيهات خاصة بدور `SEC-3`

1. **`init.sql` لا يُعاد تشغيله تلقائياً** على volume Postgres موجود؛ أبلغ `thaer` عند الحاجة لـ `docker compose down -v` (ولا تشغّله بنفسك أبداً).
2. **أقل صلاحيات (Least Privilege):** دور DB الخاص بالحارس يملك `INSERT` و`SELECT` فقط على `audit_log` + trigger يمنع `UPDATE`/`DELETE` + `pg_advisory_xact_lock` لمنع تسابق الكتابات.
3. **`verify_audit.py`:** يعيد حساب `sha256(prev_hash + canonical_json(row_without_hash))` ويطبع رقم أول سطر مكسور ويخرج بـ exit code `1` عند التلاعب (حتى لو كان التلاعب بـ superuser).
4. **قاطع الدائرة:** نوافذ 60s و600s على Redis ZSET؛ السلّم `NORMAL → HOLD_NEW → CHANNEL_FROZEN → GLOBAL_FROZEN`؛ الحد = `min(static_cap, mean + k*std)` من `guard/anomaly/models/baselines.json`؛ إعادة التشغيل تتطلب **موظفَين مختلفَين خلال 10 دقائق**.

---

## 5. قالب إطلاق سريع للوكيل

```text
Role: SEC-3 (Containment & Audit: DB Schema, Audit Log, Circuit Breaker, Sensitive Ops, Locust)
Instructor: docs/plans/AI_AGENT_INSTRUCTOR.md
Role spec: docs/plans/roles/role-sec3-containment.md
Task: [TASK_ID] — read plan/tasks/phase[N]/[TASK_FILE].md and docs/plans/phases/phase-[N]-*.md
Branch: [BRANCH]
Follow Plan -> wait for "go" -> Implement -> Ruff & Verify -> Final Report.
```
