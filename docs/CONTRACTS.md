# CONTRACTS: frozen interfaces between teams

Source: `docs/SPEC.md` §4, §5.8, §5.10 and `docs/TEAM_TASKS.md` §1. **Never edit without the change process at the end.** Pydantic mirror: `bank/common/contracts.py`.

## 1. Event envelope

| Field | Type | Allowed values / format |
| --- | --- | --- |
| `event_id` | string | UUID4 |
| `payment_id` | string | UUID4 |
| `type` | string | `CREATED`, `VALIDATED`, `APPROVED`, `LIMIT_CHECKED`, `SIGN_REQUESTED`, `SIGNED`, `SETTLED` |
| `service_id` | string | emitting service, e.g. `payments_svc` |
| `actor_id` | string | employee or service id, e.g. `emp-0142` |
| `op_type` | string | `outgoing_transfer`, `salary_batch`, `grant_permission`, `change_limit`, `add_beneficiary_bulk` |
| `channel` | string | `swift`, `rtgs`, `cliq`, `payroll` |
| `amount_jod` | string | decimal with exactly 3 dp (fils), e.g. `12500.000` |
| `beneficiary_id` | string | e.g. `ben-00031` |
| `account_id` | string | e.g. `acc-01022` |
| `ts` | string | UTC ISO-8601 with milliseconds and `Z`: `2026-11-17T10:21:04.123Z` |
| `payload` | object | free-form, default `{}` |
| `sig` | string | base64 Ed25519 signature |

Canonical JSON: `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)`. The signature covers the canonical JSON of the envelope **without** `sig`.

<!-- example:event -->
```json
{
  "event_id": "5f0c8d2e-6a41-4c1e-9b7a-0d3f1e2a4b11",
  "payment_id": "a3c1f7b2-91d4-4e0a-8f55-2b6c7d8e9f01",
  "type": "APPROVED",
  "service_id": "approvals_svc",
  "actor_id": "emp-0142",
  "op_type": "outgoing_transfer",
  "channel": "swift",
  "amount_jod": "12500.000",
  "beneficiary_id": "ben-00031",
  "account_id": "acc-01022",
  "ts": "2026-11-17T10:21:04.123Z",
  "payload": {},
  "sig": "c2lnbmF0dXJl"
}
```

### Allowed emitters (event type to service)

| Event type | `outgoing_transfer` | `salary_batch` |
| --- | --- | --- |
| CREATED | payments_svc | payroll_svc |
| VALIDATED | payments_svc | payroll_svc |
| APPROVED | approvals_svc | approvals_svc |
| LIMIT_CHECKED | limits_svc | limits_svc |
| SIGN_REQUESTED | guard | guard |
| SIGNED, SETTLED | signer_gateway | signer_gateway |

## 2. Training data

- Files `data/sim/day_01.parquet` to `day_14.parquet`, plus `data/sim/meta.json` (seed, payments per day, employees and roles).
- Columns: all event fields except `sig`, plus `is_attack` (bool, always `false` on normal days). Dtypes: strings as `string`, `amount_jod` as `string`, `ts` as `datetime64[ns, UTC]`, `payload` as JSON `string`, `is_attack` as `bool`.
- Split: `day_01` to `day_12` train, `day_13` threshold calibration, `day_14` held-out test (never used for training).

## 3. `baselines.json`

JSON Schema (draft 2020-12):

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["version", "generated_at", "window_seconds", "per_channel", "global"],
  "properties": {
    "version": {"const": 1},
    "generated_at": {"type": "string"},
    "window_seconds": {"type": "integer"},
    "per_channel": {"type": "object", "additionalProperties": {"$ref": "#/$defs/hours"}},
    "global": {"$ref": "#/$defs/hours"}
  },
  "$defs": {
    "stats": {
      "type": "object",
      "required": ["count_mean", "count_std", "sum_mean", "sum_std"],
      "properties": {
        "count_mean": {"type": "number"}, "count_std": {"type": "number"},
        "sum_mean": {"type": "number"}, "sum_std": {"type": "number"}
      }
    },
    "hours": {
      "type": "object",
      "propertyNames": {"pattern": "^([0-9]|1[0-9]|2[0-3])$"},
      "additionalProperties": {"$ref": "#/$defs/stats"}
    }
  }
}
```

Hour keys `"0"` to `"23"` are Asia/Amman hours; a missing hour means the breaker uses the static cap from `guard/policies.yaml`.

<!-- example:baselines -->
```json
{
  "version": 1,
  "generated_at": "2026-11-22T10:00:00Z",
  "window_seconds": 60,
  "per_channel": {
    "swift": {"10": {"count_mean": 4.2, "count_std": 1.9, "sum_mean": 52000.0, "sum_std": 21000.0}}
  },
  "global": {"10": {"count_mean": 12.0, "count_std": 3.1, "sum_mean": 150000.0, "sum_std": 40000.0}}
}
```

## 4. Anomaly interface

```python
# guard/anomaly/__init__.py
@dataclass
class AnomalyResult:
    score: float            # 0..1, higher is stranger
    is_anomalous: bool      # score >= threshold
    top_factors: list[str]  # English reasons, at most 3 (see docs/DECISIONS.md)
    model: str              # "markov" | "iforest" | "combined" | "stub" | "error"

def score(req: AuthorizeRequest, history: list[Event]) -> AnomalyResult: ...
```

Latency budget: under 10 ms. If it raises, the guard treats the result as unknown, adds `UNUSUAL_SEQUENCE`, and the request is HELD, not blocked. Until models exist, `guard/anomaly/stub.py` always returns `is_anomalous=False`.

## 5. Authorize request and response

`AuthorizeRequest`: `payment_id: str`, `op_type: str`, `channel: str`, `amount_jod: str`, `service_id: str`, `account_id: str | None = None`, `beneficiary_id: str | None = None`.

`X-Guard-Token` (Ed25519 signed payload): `payment_id`, `amount_jod`, `channel`, `op_type`, `account_id`, `beneficiary_id`, `decision` (`ALLOW`), `nonce`, `exp` (TTL `<= 30s`).

`AuthorizeResponse`: `decision: ALLOW|HOLD|BLOCK|FREEZE`, `reason_codes: list[str]`, `reasons_ar: list[str]`, `reasons_en: list[str]`, `risk_score: float`, `latency_ms: float`.

<!-- example:authorize_request -->
```json
{"payment_id": "a3c1f7b2-91d4-4e0a-8f55-2b6c7d8e9f01", "op_type": "outgoing_transfer", "channel": "swift", "amount_jod": "12500.000", "service_id": "payments_svc"}
```

<!-- example:authorize_response -->
```json
{"decision": "BLOCK", "reason_codes": ["UNTRUSTED_SOURCE"], "reasons_ar": ["مصدر غير معتمد"], "reasons_en": ["Untrusted source"], "risk_score": 1.0, "latency_ms": 3.2}
```

## 6. Reason codes

| Code | Arabic | English | Emitted by |
| --- | --- | --- | --- |
| UNTRUSTED_SOURCE | مصدر غير معتمد | Untrusted source | provenance |
| INCOMPLETE_CHAIN | سلسلة الموافقات ناقصة أو بغير ترتيب | Approval chain incomplete or out of order | state machine |
| MAKER_IS_CHECKER | المنشئ لا يجوز أن يوافق على عمليته | Maker cannot approve own payment | state machine |
| BAD_EVENT_SIGNATURE | توقيع حدث غير صالح | Invalid event signature | state machine |
| DUPLICATE_SIGN_REQUEST | الدفعة طُلب توقيعها مسبقاً | Payment already requested for signing | idempotency |
| VELOCITY_EXCEEDED | تجاوز حد السرعة | Velocity limit exceeded | circuit breaker |
| MULTI_CHANNEL_OUTFLOW | خروج أموال متزامن من عدة قنوات | Simultaneous outflow on multiple channels | circuit breaker |
| SENSITIVE_OP | عملية حساسة تحتاج موافقة بشرية | Sensitive operation needs human approval | sensitive ops |
| UNUSUAL_SEQUENCE | تسلسل غير مألوف | Unusual sequence | anomaly |
| STEP_TIMEOUT | انتهت مهلة خطوة في السلسلة | Workflow step timed out | state machine |
| NEW_OP_TYPE | نوع عملية جديد لهذه الخدمة | Operation type new for this service | sensitive ops |
| NEW_BENEFICIARY_LARGE | مستفيد جديد بمبلغ كبير | New beneficiary with large amount | sensitive ops |
| OFF_HOURS_LARGE | مبلغ كبير خارج ساعات العمل | Large amount outside business hours | sensitive ops |
| GUARD_ERROR | خطأ داخلي في الحارس | Internal guard error | decision |
| UNAUTHORIZED_EMITTER | جهة إصدار حدث غير مصرح لها | Unauthorized event emitter | state machine |
| DUAL_APPROVAL_MISSING | الموافقة الثنائية مطلوبة ولم تكتمل | Dual approval required but missing | state machine |
| CHAIN_MISMATCH | عدم تطابق بيانات سلسلة الأحداث | Event chain field mismatch | state machine |
| OP_NOT_ALLOWED | نوع العملية غير مسموح لهذه الخدمة | Operation type not allowed for service | provenance |

## 7. Change process

Any change to this file or `bank/common/contracts.py` needs approval from SEC-4 (team lead) and the owner of every affected component, recorded in the PR description. Each new reason code goes into `guard/reasons.py` with Arabic and English text in the same PR.
