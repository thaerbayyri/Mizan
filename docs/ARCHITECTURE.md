# Architecture — Flow Guard (`docs/ARCHITECTURE.md`)

> **Flow Guard (Mizan)** is an independent guard service sitting in front of the bank's signing gateway. It allows a payment to be signed only after verifying approval sequencing, container identity and image digest, velocity limits, and anomaly scores, while persisting the decision to a hash-chained audit log before returning a response.

## 1. Network Topology, Services, and Attack Path

```mermaid
flowchart LR
  subgraph bank_net["Bank Network (bank_net)"]
    PAY["payments_svc"]
    APP["approvals_svc"]
    LIM["limits_svc"]
    PRL["payroll_svc"]
    REC["recorder"]
    ROG["rogue (attacker container)"]
  end

  subgraph guard_internal["Isolated Guard Network (guard_internal)"]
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

  ROG -.->|"Attack path (stolen cert / missing approvals)"| GNX
  linkStyle 12 stroke:#dc2626,stroke-width:3px,stroke-dasharray:5 5
```

## 2. Normal Payment Sequence vs. Blocked Attack

```mermaid
sequenceDiagram
  participant P as payments_svc
  participant GNX as guard_nginx
  participant G as guard
  participant D as docker-proxy
  participant S as signer_gateway

  Note over P,S: Normal payment with full approval chain
  P->>GNX: POST /authorize (mTLS cert)
  GNX->>G: Forward + X-Client-CN
  G->>D: Inspect container image ID
  D-->>G: Pinned SHA-256 match
  G->>G: State machine + breaker + AI + audit log
  G->>S: POST /sign + short-lived X-Guard-Token
  S-->>G: 200 SIGNED
  G-->>P: 200 ALLOW

  Note over P,S: Rogue container attack or payment without approvals
  P->>GNX: POST /authorize (stolen cert / missing chain)
  GNX->>G: Forward + X-Client-CN
  G->>D: Inspect caller image ID
  D-->>G: Mismatch (untrusted image)
  G->>G: Audit BLOCK (UNTRUSTED_SOURCE)
  G-->>P: 200 BLOCK (signer gateway is never contacted)
```

## 3. Trust Boundaries and Fail-Closed Behavior

- **Trust Boundary 1 (`guard_nginx`):** Mandatory mTLS termination; any request without a valid certificate from the internal CA is rejected with `HTTP 400`.
- **Trust Boundary 2 (`guard`):** Isolated on `guard_internal` and does not expose port `8000` to the host; verifies caller container image digests via `docker-proxy` (`CONTAINERS=1` only).
- **Trust Boundary 3 (`signer_gateway`):** In `SIGNER_MODE=guarded`, rejects any request without a valid, short-lived (`<= 30s`), single-use `X-Guard-Token`.
- **Fail-Closed Behavior:** If the guard, Redis, PostgreSQL, or audit log persistence fails, no `ALLOW` decision is issued and the signing gateway rejects all requests (`403`).

---

## Summary

Flow Guard sits in front of the bank's signing gateway (`signer_gateway`) on an isolated Docker network (`guard_internal`), reachable only through `guard_nginx` (mandatory mTLS). Every authorization verifies:
1. Caller identity (`X-Client-CN`) and pinned container image ID via read-only `docker-proxy`.
2. Strict workflow ordering, Ed25519 event signatures, segregation of duties, and dual approval (`guard/state_machine.py`).
3. Sliding-window dynamic circuit breaker (`guard/circuit_breaker.py`).
4. Sensitive ops gate and HOLD-only combined anomaly scoring (`guard/anomaly/combined.py`).
5. Hash-chained audit persistence **before** returning any decision. Failures always fail closed.
