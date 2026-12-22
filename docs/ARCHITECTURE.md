# البنية المعمارية — حارس تسلسل العمليات (`docs/ARCHITECTURE.md`)

> نظام **Flow Guard (Mizan)** هو حارس مستقل يعمل أمام بوابة التوقيع المصرفية. لا يوقّع الحارس أي دفعة إلا بعد التحقق من تسلسل الموافقات، وإثبات هوية الحاوية وصورتها، وحدود السرعة، ونتائج كشف الشذوذ، مع كتابة القرار في سجل تدقيق متسلسل قبل إرجاع الرد.

## 1. مخطط الشبكات والخدمات ومسار الهجوم

```mermaid
flowchart LR
  subgraph bank_net["شبكة البنك (bank_net)"]
    PAY["payments_svc"]
    APP["approvals_svc"]
    LIM["limits_svc"]
    PRL["payroll_svc"]
    REC["recorder"]
    ROG["rogue (حاوية دخيلة)"]
  end

  subgraph guard_internal["شبكة الحارس المعزولة (guard_internal)"]
    GNX["guard_nginx (mTLS :8443)"]
    GRD["guard (:8000)"]
    DPX["docker-proxy (read-only)"]
    SNX["signer_nginx (mTLS)"]
    SGN["signer_gateway"]
    RDS["Redis 7"]
    PGS["PostgreSQL 16"]
  end

  PAY -->|"mTLS + Ed25519"| GNX
  PRL -->|"mTLS + Ed25519"| GNX
  GNX -->|"X-Client-CN"| GRD
  GRD -->|"image digest check"| DPX
  GRD --> RDS
  GRD --> PGS
  GRD -->|"ALLOW + X-Guard-Token"| SNX
  SNX --> SGN
  SGN --> PGS
  REC --> RDS
  REC --> PGS

  ROG -.->|"مسار الهجوم (شهادة مسروقة / بدون موافقات)"| GNX
  linkStyle 12 stroke:#dc2626,stroke-width:3px,stroke-dasharray:5 5
```

## 2. تسلسل الدفعة الطبيعية مقابل الهجوم المحظور

```mermaid
sequenceDiagram
  participant P as payments_svc
  participant GNX as guard_nginx
  participant G as guard
  participant D as docker-proxy
  participant S as signer_gateway

  Note over P,S: دفعة طبيعية كاملة الموافقات
  P->>GNX: POST /authorize (mTLS cert)
  GNX->>G: Forward + X-Client-CN
  G->>D: Inspect container image ID
  D-->>G: Pinned SHA-256 match
  G->>G: State machine + breaker + AI + audit log
  G->>S: POST /sign + short-lived X-Guard-Token
  S-->>G: 200 SIGNED
  G-->>P: 200 ALLOW

  Note over P,S: هجوم حاوية دخيلة أو دفعة بدون موافقات
  P->>GNX: POST /authorize (stolen cert / missing chain)
  GNX->>G: Forward + X-Client-CN
  G->>D: Inspect caller image ID
  D-->>G: Mismatch (untrusted image)
  G->>G: Audit BLOCK (UNTRUSTED_SOURCE)
  G-->>P: 200 BLOCK (لا يتم الاتصال ببوابة التوقيع)
```

## 3. حدود الثقة وسلوك Fail-Closed

- **حد الثقة الأول (`guard_nginx`):** إنهاء mTLS الإلزامي؛ يُرفض أي طلب بدون شهادة صالحة من CA الداخلي بـ `HTTP 400`.
- **حد الثقة الثاني (`guard`):** معزول داخل `guard_internal` ولا يكشف المنفذ `8000` للمضيف؛ يتحقق من صورة الحاوية عبر `docker-proxy` (`CONTAINERS=1` فقط).
- **حد الثقة الثالث (`signer_gateway`):** في وضع `SIGNER_MODE=guarded` يرفض أي طلب بدون `X-Guard-Token` صالح وقصير العمر (`<= 30s`) وغير مكرر.
- **سلوك `fail-closed`:** عند تعطل الحارس أو Redis أو Postgres أو فشل كتابة سجل التدقيق، لا يصدر أي قرار `ALLOW` وترفض بوابة التوقيع كل الطلبات (`403`).

---

# Architecture (English Summary)

Flow Guard sits in front of the bank's signing gateway (`signer_gateway`) on an isolated Docker network (`guard_internal`), reachable only through `guard_nginx` (mandatory mTLS). Every authorization verifies:
1. Caller identity (`X-Client-CN`) and pinned container image ID via read-only `docker-proxy`.
2. Strict workflow ordering, Ed25519 event signatures, segregation of duties, and dual approval (`guard/state_machine.py`).
3. Sliding-window dynamic circuit breaker (`guard/circuit_breaker.py`).
4. Sensitive ops gate and HOLD-only combined anomaly scoring (`guard/anomaly/combined.py`).
5. Hash-chained audit persistence **before** returning any decision. Failures always fail closed.
