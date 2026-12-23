# omar tasks

**Role:** Cybersecurity  
**Tracks:** SEC-1, SEC-2  


Do tasks in the order below; do not start one before its dependencies are merged to `main`. Each task file holds the full ready-to-paste prompt, verify commands and who is waiting on it. Use `ROLE_PROMPT.md` first.


## SEC-1: source and identity (certs, mTLS, signer gateway, provenance)

Owned files: infra/certs/, infra/nginx/, bank/signer_gateway.py, guard/provenance.py, guard/attestor.py, scripts/pin_images.py

| # | Task | Phase | Branch | Depends on | File |
| --- | --- | --- | --- | --- | --- |
| 1 | **P0-C** Local certs | 0 | `sec1/certs` | P0-A | [`phase0/P0-C_SEC-1_certs.md`](../tasks/phase0/P0-C_SEC-1_certs.md) |
| 2 | **P1-C** Signing gateway in `legacy` mode | 1 | `sec1/signer-legacy` | P0-C, P0-D, P0-E | [`phase1/P1-C_SEC-1_signer-legacy.md`](../tasks/phase1/P1-C_SEC-1_signer-legacy.md) |
| 3 | **P2-C** mTLS and provenance | 2 | `sec1/provenance` | P0-C. Start immediately — all logic is testable with a mocked attestor. Full Scenario 1 test needs the guard API built by SEC-4 in parallel | [`phase2/P2-C_SEC-1_mtls-provenance.md`](../tasks/phase2/P2-C_SEC-1_mtls-provenance.md) |
| 4 | **P2-D** Signing gateway in `guarded` mode | 2 | `sec1/signer-guarded` | P2-C, P0-D, and signing token from P2-E | [`phase2/P2-D_SEC-1_signer-guarded.md`](../tasks/phase2/P2-D_SEC-1_signer-guarded.md) |
| 5 | **P4-F** Documentation | 4 | `sec1/docs` or `sec2/docs` | G3 | [`phase4/P4-F_SEC-1_docs.md`](../tasks/phase4/P4-F_SEC-1_docs.md) |

## SEC-2: approval-chain integrity (signing keys, payroll, state machine, policies)

Owned files: infra/keys/gen_keys.py, bank/common/signing.py, bank/common/events.py, bank/payroll_svc.py, guard/state_machine.py, guard/policies.py

| # | Task | Phase | Branch | Depends on | File |
| --- | --- | --- | --- | --- | --- |
| 1 | **P0-D** Signing and keys | 0 | `sec2/signing` | P0-B | [`phase0/P0-D_SEC-2_signing-keys.md`](../tasks/phase0/P0-D_SEC-2_signing-keys.md) |
| 2 | **P1-B** Payroll service and event review | 1 | `sec2/payroll` | P1-A (can start once `service_base.py` is merged) | [`phase1/P1-B_SEC-2_payroll-emitters.md`](../tasks/phase1/P1-B_SEC-2_payroll-emitters.md) |
| 3 | **P2-B** Policies, state machine, and replay prevention | 2 | `sec2/state-machine` | P0-D (can start in Phase 1) | [`phase2/P2-B_SEC-2_state-machine.md`](../tasks/phase2/P2-B_SEC-2_state-machine.md) |
| 4 | **P4-F** Documentation | 4 | `sec1/docs` or `sec2/docs` | G3 | [`phase4/P4-F_SEC-1_docs.md`](../tasks/phase4/P4-F_SEC-1_docs.md) |
