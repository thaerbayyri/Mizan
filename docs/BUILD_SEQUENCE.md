# Build sequence and gates

Derived from the phase table in `flow-guard-tasks/README.md`. Each gate G0..G4 closes a phase; do not start the next phase's dependent tasks before the gate is met.

| Phase | Goal | When | Gate |
| --- | --- | --- | --- |
| 0 | Shared foundation: skeleton, contracts, certs, keys, DB schema, seed data | 21 Nov 08:30-12:00 | G0 |
| 1 | Mock bank and data: services, legacy signer, audit log, generator, first models | 21 Nov 12:00-22:00 | G1 |
| 2 | Attack and deterministic guard: rogue container, state machine, mTLS, `/authorize`, training | 21 Nov night to 22 Nov 14:00 | G2 |
| 3 | AI integration: final Markov, thresholds, dynamic breaker, integration review | 22 Nov 14:00-23:00 | G3 |
| 4 | Full verification and numbers: guarded attack, red team, Locust, dashboard, docs, clean run | 23 Nov | G4 |
| 5 | Demo: script, `make demo`, backup video | 24 Nov | none |

Task order per member: see `flow-guard-tasks/README.md`. Interfaces: `docs/CONTRACTS.md` (created by P0-B).
