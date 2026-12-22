# بطاقة دور الوكيل: `SEC-1` (المصدر والهوية: الشهادات، mTLS، بوابة التوقيع، الإثبات)

> **المنسّق البشري:** `thaer` · **النطاق:** إيقاف هجوم Binance (السيناريو 1) ووضع الحماية لبوابة التوقيع (السيناريو 11).
> **المرجع العام:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md) · **المصدر الأصلي:** [`plan/omar-tasks/TASKS.md`](../../../plan/omar-tasks/TASKS.md)

---

## 1. الملفات المملوكة لهذا الدور

**ملفات موجودة حالياً `[STUB]` أو `[CONFIG]`:**
- `infra/nginx/guard.conf`, `infra/nginx/signer.conf` `[CONFIG — حالياً HTTP]`
- `bank/signer_gateway.py`, `guard/provenance.py`, `guard/attestor.py`, `scripts/pin_images.py` `[STUB]`
- `docs/DECISIONS.md` (أقسام provenance/mTLS في `P4-F`)

**ملفات جديدة مطلوبة بموجب مهام `P*.md` `[CREATE]`:**
- `infra/certs/gen_certs.sh`, `infra/certs/README.md`
- `tests/unit/test_certs.py`, `tests/unit/test_provenance.py`
- `tests/integration/test_signer_legacy.py`, `tests/integration/test_signer_guarded.py`
- `tests/scenarios/test_01_rogue_container.py`, `tests/scenarios/test_11_fail_closed.py`
- `docs/ARCHITECTURE.md` (في `P4-F`)

**مداخل الملفات المشتركة `[ENTRY]`:**
- `docker-compose.yml`: مداخل `signer_gateway`, `signer_nginx`, `guard_nginx`, `docker-proxy` فقط (بالتسلسل — لا تزامن مع أدوار أخرى).

**ممنوع لمسها `[FORBIDDEN]`:** `guard/{api,decision,reasons,token,state_machine,policies,idempotency,circuit_breaker,sensitive_ops,review,api_review,audit_log}.py`, `guard/anomaly/*`, `bank/{payments,approvals,limits,payroll}_svc.py`, `bank/common/*`, `infra/keys/*`, `infra/sql/*`, `simulator/*`, `dashboard/*`.

---

## 2. تسلسل المهام بالترتيب

| المرحلة | المهمة | العنوان | الفرع | يعتمد على | ملف البرومبت |
| --- | --- | --- | --- | --- | --- |
| 0 | `P0-C` | الشهادات المحلية (`gen_certs.sh`) | `sec1/certs` | `P0-A` | [`P0-C`](../../../plan/tasks/phase0/P0-C_SEC-1_certs.md) |
| 1 | `P1-C` | بوابة التوقيع بالوضع القديم (`legacy`) | `sec1/signer-legacy` | `P0-C`, `P0-D`, `P0-E` | [`P1-C`](../../../plan/tasks/phase1/P1-C_SEC-1_signer-legacy.md) |
| 2 | `P2-C` | mTLS وإثبات المصدر وتثبيت الصور (S01) | `sec1/provenance` | `P0-C` | [`P2-C`](../../../plan/tasks/phase2/P2-C_SEC-1_mtls-provenance.md) |
| 2 | `P2-D` | بوابة التوقيع بالوضع المحمي + fail-closed (S11) | `sec1/signer-guarded` | `P2-C`, `P0-D`, `P2-E` | [`P2-D`](../../../plan/tasks/phase2/P2-D_SEC-1_signer-guarded.md) |
| 4 | `P4-F` | التوثيق المعماري (`ARCHITECTURE.md` + قرارات mTLS/provenance) | `sec1/docs` | `G3` | [`P4-F`](../../../plan/tasks/phase4/P4-F_SEC-1_docs.md) |

---

## 3. التسليمات والربط مع الأدوار الأخرى

- **يستلم من:** `SEC-2` (`bank/common/signing.py` و`verify_token` / `infra/keys/registry.json`), `SEC-3` (`init.sql`), `SEC-4` (`guard/token.py` و`guard/api.py`).
- **يسلّم إلى:**
  - `SEC-4`: `guard/provenance.py`, `guard_nginx`, `signer_nginx`, `guard/trusted_images.lock.json` (لـ `P2-E`).
  - `AI-1`: `signer_gateway` (لـ `P2-J`).
- **رموز أسباب تطلبها من `thaer` / `SEC-4` في `guard/reasons.py`:**
  - `UNTRUSTED_SOURCE` (موجود في `CONTRACTS.md`)
  - **`OP_NOT_ALLOWED`** (غير موجود في `CONTRACTS.md` — اطلب موافقة `thaer` في `P2-C`!)

---

## 4. تنبيهات خاصة بدور `SEC-1`

1. **Windows:** `infra/certs/gen_certs.sh` يتطلب `bash` (Git Bash أو WSL) و`openssl`. ادعم متغير `CERTS_DIR` لاختبارات `pytest` المؤقتة، واضبط `chmod 600` على المفاتيح.
2. **نسخة الشهادة المسروقة (للعرض فقط):** ينسخ `gen_certs.sh` شهادة ومفتاح `payments_svc` إلى `infra/secrets/certs/stolen/` مع تعليق واضح أن هذا مقصود لسيناريو هجوم Binance.
3. **عنوان IP في `attestor.py`:** nginx يرى IP العميل على شبكة `bank_net`؛ يجب البحث في `NetworkSettings.Networks.*.IPAddress` (وتوثيق `bank_net`). عند أي خطأ من `docker-socket-proxy` تُرجع `None` (fail-closed).
4. **nginx على Alpine:** استخدم `127.0.0.1` في healthchecks وليس `localhost`. واجعل `proxy_set_header X-Client-CN` يمحو أي قيمة قادمة من العميل ويستبدلها بـ CN المستخرج من شهادة mTLS.
5. **بوابة التوقيع المحمية (`P2-D`):** `X-Client-CN == "guard"` + توكن `X-Guard-Token` صالح ومطابق للجسم (`payment_id`, `amount_jod`, `channel`) + `exp <= 30s` + nonce في Redis (`SET NX EX 60`).

---

## 5. قالب إطلاق سريع للوكيل

```text
Role: SEC-1 (Source & Identity: Certs, mTLS, Signer, Attestor, Provenance, Architecture Docs)
Instructor: docs/plans/AI_AGENT_INSTRUCTOR.md
Role spec: docs/plans/roles/role-sec1-provenance.md
Task: [TASK_ID] — read plan/tasks/phase[N]/[TASK_FILE].md and docs/plans/phases/phase-[N]-*.md
Branch: [BRANCH]
Follow Plan -> wait for "go" -> Implement -> Ruff & Verify -> Final Report.
```
