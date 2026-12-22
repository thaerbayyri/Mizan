# بطاقة دور الوكيل: `SEC-2` (سلامة سلسلة الموافقات: التوقيع، الرواتب، السياسات، آلة الحالات)

> **المنسّق البشري:** `thaer` · **النطاق:** ضمان عدم توقيع أي عملية بدون سلسلة موافقات مكتملة وموقّعة بترتيب صارم وMaker≠Checker ومنع التكرار (السيناريوهات 2، 3، 4، 5).
> **المرجع العام:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md) · **المصدر الأصلي:** [`plan/omar-tasks/TASKS.md`](../../../plan/omar-tasks/TASKS.md)

---

## 1. الملفات المملوكة لهذا الدور (القائمة الموحدة والمحدّثة)

**ملفات موجودة حالياً `[STUB]`:**
- `infra/keys/gen_keys.py`
- `bank/common/signing.py`, `bank/common/events.py`
- `bank/payroll_svc.py`
- `guard/state_machine.py`, `guard/policies.py`
- `docs/DECISIONS.md` (أقسام التوقيع وآلة الحالات والسياسات في `P4-F`) و`README.md` (قسمَي "How to change policy" و"Limitations" في `P4-F`)

**ملفات جديدة مطلوبة بموجب مهام `P*.md` `[CREATE]`:**
- `bank/common/canonical.py` (`P0-D`)
- `guard/idempotency.py` (`P2-B` — كانت مفقودة من `ROLE_PROMPT.md` القديم!)
- `tests/unit/test_signing.py`, `tests/unit/test_emitters.py`, `tests/unit/test_policies.py`, `tests/unit/test_state_machine.py`
- `tests/integration/test_payroll.py`
- `tests/scenarios/test_02_*.py` … `tests/scenarios/test_05_*.py`

**مداخل الملفات المشتركة `[ENTRY]`:**
- `docker-compose.yml`: مدخل `payroll_svc` فقط (في `P1-B`).

**ممنوع لمسها `[FORBIDDEN]`:** `bank/{payments,approvals,limits}_svc.py`, `bank/signer_gateway.py`, `bank/common/{clients,config,clock,contracts,bus,db,service_base}.py`, `guard/{api,decision,reasons,token,provenance,attestor,circuit_breaker,sensitive_ops,review,api_review,audit_log}.py`, `guard/anomaly/*`, `infra/{certs,nginx,sql}/*`, `simulator/*`, `dashboard/*`.

---

## 2. تسلسل المهام بالترتيب

| المرحلة | المهمة | العنوان | الفرع | يعتمد على | ملف البرومبت |
| --- | --- | --- | --- | --- | --- |
| 0 | `P0-D` | التوقيع القانوني ومفاتيح Ed25519 | `sec2/signing` | `P0-B` | [`P0-D`](../../../plan/tasks/phase0/P0-D_SEC-2_signing-keys.md) |
| 1 | `P1-B` | خدمة الرواتب ومراجعة المرسلين | `sec2/payroll` | `P1-A` (`service_base.py`) | [`P1-B`](../../../plan/tasks/phase1/P1-B_SEC-2_payroll-emitters.md) |
| 2 | `P2-B` | السياسات وآلة الحالات ومنع التكرار (S02–S05) | `sec2/state-machine` | `P0-D` | [`P2-B`](../../../plan/tasks/phase2/P2-B_SEC-2_state-machine.md) |
| 4 | `P4-F` | التوثيق (قرارات التوقيع/الحالات/السياسات + README) | `sec2/docs` | `G3` | [`P4-F`](../../../plan/tasks/phase4/P4-F_SEC-1_docs.md) |

---

## 3. التسليمات والربط مع الأدوار الأخرى

- **يستلم من:** `SEC-4` (`bank/common/contracts.py`, `bank/common/service_base.py`, `guard/policies.yaml`).
- **يسلّم إلى:**
  - الكل: `infra/keys/registry.json` و`bank/common/signing.py` (بوابة `G0`).
  - `SEC-4`: `guard/policies.py`, `guard/state_machine.py`, `guard/idempotency.py` (لـ `P2-E`).
  - `SEC-1`: `verify_token` / `registry.json` (لـ `P2-D`).
- **رموز أسباب تطلبها من `thaer` / `SEC-4` في `guard/reasons.py`:**
  - موجودة في `CONTRACTS.md`: `BAD_EVENT_SIGNATURE`, `INCOMPLETE_CHAIN`, `MAKER_IS_CHECKER`, `STEP_TIMEOUT`, `DUPLICATE_SIGN_REQUEST`
  - **جديدة تحتاج موافقة `thaer`:** `UNAUTHORIZED_EMITTER`, `DUAL_APPROVAL_MISSING`, `CHAIN_MISMATCH`

---

## 4. تنبيهات خاصة بدور `SEC-2`

1. **JSON القانوني:** `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)` مع استبعاد `"sig"` عند التوقيع/التحقق.
2. **آلة الحالات دالة نقية:** `evaluate(events, request, policy, registry, now) -> Result(ok, reasons)` — تجمع **كل** الأسباب الفاشلة لا أول سبب فقط، وبزمن أقل من **`5ms`** لسلسلة من 7 أحداث.
3. **منع التكرار:** `claim(payment_id, redis) -> bool` باستخدام `SET authorized:{payment_id} NX EX 86400`.
4. **سياسة فاسدة تمنع الإقلاع:** `load_policy(path)` يرفع `PolicyError` عند أي خطأ.
5. **المفاتيح الخاصة:** في `infra/secrets/keys/<svc>.pem` (gitignored)، والعامة فقط في `infra/keys/registry.json`.

---

## 5. قالب إطلاق سريع للوكيل

```text
Role: SEC-2 (Approval-Chain Integrity: Ed25519, Payroll, Policies, State Machine, Idempotency)
Instructor: docs/plans/AI_AGENT_INSTRUCTOR.md
Role spec: docs/plans/roles/role-sec2-state-machine.md
Task: [TASK_ID] — read plan/tasks/phase[N]/[TASK_FILE].md and docs/plans/phases/phase-[N]-*.md
Branch: [BRANCH]
Follow Plan -> wait for "go" -> Implement -> Ruff & Verify -> Final Report.
```
