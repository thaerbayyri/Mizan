# بطاقة دور الوكيل: `SEC-4` (القائد المعماري، خدمات البنك، واجهة الحارس، الفريق الأحمر والتكامل)

> **المنسّق البشري:** `thaer` · **النطاق:** المعمارية والعقود، خدمات البنك الأساسية، هجوم خط الأساس، واجهة الحارس والقرار، رموز الأسباب، مراجعة الدمج، الفريق الأحمر، والعرض الحي.
> **المرجع العام:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md) · **المصدر الأصلي:** [`plan/thaer-tasks/TASKS.md`](../../../plan/thaer-tasks/TASKS.md)

---

## 1. الملفات المملوكة لهذا الدور (القائمة الموحدة والمحدّثة)

**ملفات موجودة حالياً `[STUB]` أو `[DONE]`:**
- `bank/payments_svc.py`, `bank/approvals_svc.py`, `bank/limits_svc.py` `[STUB]`
- `bank/common/{clients,config,clock}.py` `[STUB]`, `bank/common/contracts.py` `[DONE — frozen]`
- `guard/api.py`, `guard/decision.py`, `guard/reasons.py` `[STUB]`
- `guard/Dockerfile`, `bank/Dockerfile` `[DONE base]`
- `simulator/attacks/binance_replay.py`, `simulator/attacks/rogue/Dockerfile` `[STUB / DONE base]`
- `scripts/run_baseline.py`, `scripts/run_guarded.py`, `scripts/report.py` `[STUB]`
- `docs/CONTRACTS.md` `[DONE — frozen]`, `docs/GATES.md` `[CREATED]`

**ملفات جديدة مطلوبة بموجب مهام `P*.md` `[CREATE]`:**
- `guard/policies.yaml` (**مفقود — أول إجراء في `Phase 0`!**)
- `bank/common/bus.py`, `bank/common/db.py`, `bank/common/service_base.py`, `bank/recorder.py`
- `guard/token.py` (`P2-E` — mint/verify signing tokens; coordinate signature helper with `SEC-2`)
- `simulator/attacks/rogue/attacker.py`
- `scripts/run_all_scenarios.py`, `scripts/demo.py`
- `tests/integration/test_e2e_payment.py`, `tests/integration/test_baseline_attack.py`, `tests/integration/test_guard_flow.py`
- `tests/unit/test_decision.py`, `tests/unit/test_reasons.py`, `tests/redteam/*.py`
- `docs/RED_TEAM.md`, `docs/DEMO.md`, `results/*`

**مداخل الملفات المشتركة `[ENTRY]`:**
- `docker-compose.yml`: مداخل `payments_svc`, `approvals_svc`, `limits_svc`, `guard` (`guard_internal` **فقط**), وprofile `attack` (`rogue`).
- `Makefile`: `baseline`, `guarded`, `report`, `demo` (واعتماد أهداف باقي الأدوار).

**ممنوع لمسها `[FORBIDDEN]`:** `bank/payroll_svc.py`, `bank/signer_gateway.py`, `bank/common/{signing,events,canonical}.py`, `guard/{state_machine,policies,idempotency,provenance,attestor,circuit_breaker,sensitive_ops,review,api_review,audit_log}.py`, `guard/anomaly/*`, `infra/certs/*`, `infra/keys/*`, `infra/nginx/*`, `infra/sql/*`, `dashboard/*`, `simulator/{normal_day,offline_generator,seed_data,common,distributions}.py`, `simulator/attacks/scenarios.py`.

---

## 2. تسلسل المهام بالترتيب

| المرحلة | المهمة | العنوان | الفرع | يعتمد على | الحالة | ملف البرومبت |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | `P0-A` | هيكل المستودع (M0) | `main` | لا شيء | ✅ منجز (ينقص `policies.yaml`) | [`P0-A`](../../../plan/tasks/phase0/P0-A_SEC-4_repo-skeleton.md) |
| 0 | `P0-B` | ملف العقود المشتركة | `sec4/contracts` | `P0-A` | ✅ منجز | [`P0-B`](../../../plan/tasks/phase0/P0-B_SEC-4_contracts.md) |
| 0 | Pre-wave | إنشاء `guard/policies.yaml` من `SPEC.md` §5.10 | `sec4/policies-yaml` | `P0-A` | ⏳ **ابدأ بها** | [`SPEC.md`](../../SPEC.md) §5.10 |
| 1 | `P1-A` | خدمات البنك ومسجّل الأحداث (M1) | `sec4/bank` | `G0` (`P0-D`, `P0-E`) | ⏳ | [`P1-A`](../../../plan/tasks/phase1/P1-A_SEC-4_bank-services.md) |
| 2 | `P2-A` | الحاوية الدخيلة وخط الأساس للهجوم | `sec4/attack` | `G1` | ⏳ | [`P2-A`](../../../plan/tasks/phase2/P2-A_SEC-4_rogue-baseline.md) |
| 2 | `P2-E` | واجهة الحارس ومنطق القرار (`reasons.py`, `token.py`) | `sec4/guard-api` | `P2-B`, `P2-C`, `P1-D`, `P1-E`, `P0-H` | ⏳ | [`P2-E`](../../../plan/tasks/phase2/P2-E_SEC-4_guard-api-decision.md) |
| 3 | `P3-F` | مراجعة الدمج وإغلاق `G3` | `sec4/integration` | `P3-B`, `P3-D` | ⏳ | [`P3-F`](../../../plan/tasks/phase3/P3-F_SEC-4_integration-review.md) |
| 4 | `P4-A` | الهجوم مع الحارس وتقرير `results/metrics.md` | `sec4/report` | `G3` | ⏳ | [`P4-A`](../../../plan/tasks/phase4/P4-A_SEC-4_guarded-report.md) |
| 4 | `P4-B` | محاولات كسر الحارس (`docs/RED_TEAM.md`) | `sec4/red-team` | `G3` | ⏳ | [`P4-B`](../../../plan/tasks/phase4/P4-B_SEC-4_red-team.md) |
| 5 | `P5-A` | نص العرض وأمر `make demo` | `sec4/demo` | `G4` | ⏳ | [`P5-A`](../../../plan/tasks/phase5/P5-A_SEC-4_demo.md) |

---

## 3. التسليمات والربط مع الأدوار الأخرى

- **يستلم من:** `SEC-2` (`signing.py`, `state_machine.py`, `policies.py`, `idempotency.py`), `SEC-1` (`provenance.py`, `guard_nginx`, `signer_nginx`), `SEC-3` (`init.sql`, `audit_log.py`, `circuit_breaker.py`, `api_review.py`), `AI-3` (`anomaly.score`, `ai_eval.md`).
- **يسلّم إلى:**
  - `SEC-2`: `bank/common/service_base.py` (مهمة `P1-B`).
  - `SEC-1`: `guard/token.py` + `X-Guard-Token` (مهمة `P2-D`).
  - `SEC-3`: `guard/api.py` + `include_router` (مهمة `P2-F`).
  - `AI-1`: `GET /decisions?since=` (مهمة `P2-J`) و`P5-A` (مهمة `P5-B`).
  - `AI-3`: `results/metrics.md` (مهمة `P4-E`).

---

## 4. تنبيهات خاصة بدور `SEC-4`

1. **`guard/reasons.py`:** يشمل الرموز الـ 14 من `CONTRACTS.md` §6، وبعد موافقة `thaer` يشمل أيضاً الـ 4 الإضافية (`UNAUTHORIZED_EMITTER`, `DUAL_APPROVAL_MISSING`, `CHAIN_MISMATCH`, `OP_NOT_ALLOWED`). يجب وجود اختبار آلي يؤكد أن كل رمز مستخدم في `guard/` له نص عربي وإنجليزي.
2. **عزل `guard`:** يبقى الحارس على شبكة `guard_internal` فقط. لا يُضاف أبداً إلى `bank_net` ولا يحمل أي مفاتيح توقيع خاصة بالبنك.
3. **ترتيب القرار (`SPEC.md` §5.8):** `provenance → state_machine → idempotency → circuit_breaker → sensitive_ops → anomaly.score`، ثم `audit_log.append` **قبل** إرجاع الرد.
4. **ملاحظة `approvals_svc`:** لا يفرض maker≠checker بنفسه (عمداً ليثبت الحارس التقاط المخالفة).

---

## 5. قالب إطلاق سريع للوكيل

```text
Role: SEC-4 (Lead, Bank Core, Guard API, Red Team, Integration, Demo)
Instructor: docs/plans/AI_AGENT_INSTRUCTOR.md
Role spec: docs/plans/roles/role-sec4-lead-integration.md
Task: [TASK_ID] — read plan/tasks/phase[N]/[TASK_FILE].md and docs/plans/phases/phase-[N]-*.md
Branch: [BRANCH]
Follow Plan -> wait for "go" -> Implement -> Ruff & Verify -> Final Report.
```
