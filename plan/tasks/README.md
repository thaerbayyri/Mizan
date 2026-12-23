# Flow Guard: Task Files Index

Last updated: November 21, 2026 · @bmt

Each file in this directory represents a single independent task and contains: title, responsible member, prerequisites, implementation steps, the full ready-to-paste coding agent prompt, verification commands, and downstream dependents.

**Rule:** Execute your tasks in the exact order listed under your name, and do not start a task before its dependencies are merged into `main`.

## By Member

### SEC-4 (Thaer): Lead, Red Team & Integration

| # | Task | Phase | File |
| --- | --- | --- | --- |
| 1 | **P0-A** · Repo Skeleton (M0) | 0 | [`phase0/P0-A_SEC-4_repo-skeleton.md`](phase0/P0-A_SEC-4_repo-skeleton.md) |
| 2 | **P0-B** · Shared Contracts File | 0 | [`phase0/P0-B_SEC-4_contracts.md`](phase0/P0-B_SEC-4_contracts.md) |
| 3 | **P1-A** · Bank Services & Event Logger (M1) | 1 | [`phase1/P1-A_SEC-4_bank-services.md`](phase1/P1-A_SEC-4_bank-services.md) |
| 4 | **P2-A** · Rogue Container & Attack Baseline | 2 | [`phase2/P2-A_SEC-4_rogue-baseline.md`](phase2/P2-A_SEC-4_rogue-baseline.md) |
| 5 | **P2-E** · Guard API & Decision Logic | 2 | [`phase2/P2-E_SEC-4_guard-api-decision.md`](phase2/P2-E_SEC-4_guard-api-decision.md) |
| 6 | **P3-F** · Integration Review | 3 | [`phase3/P3-F_SEC-4_integration-review.md`](phase3/P3-F_SEC-4_integration-review.md) |
| 7 | **P4-A** · Guarded Attack & Report | 4 | [`phase4/P4-A_SEC-4_guarded-report.md`](phase4/P4-A_SEC-4_guarded-report.md) |
| 8 | **P4-B** · Red Team Attempts Against Guard | 4 | [`phase4/P4-B_SEC-4_red-team.md`](phase4/P4-B_SEC-4_red-team.md) |
| 9 | **P5-A** · Demo Script & `make demo` | 5 | [`phase5/P5-A_SEC-4_demo.md`](phase5/P5-A_SEC-4_demo.md) |

### SEC-1: Source & Identity

| # | Task | Phase | File |
| --- | --- | --- | --- |
| 1 | **P0-C** · Local Certificates | 0 | [`phase0/P0-C_SEC-1_certs.md`](phase0/P0-C_SEC-1_certs.md) |
| 2 | **P1-C** · Signing Gateway (Legacy Mode) | 1 | [`phase1/P1-C_SEC-1_signer-legacy.md`](phase1/P1-C_SEC-1_signer-legacy.md) |
| 3 | **P2-C** · mTLS & Provenance | 2 | [`phase2/P2-C_SEC-1_mtls-provenance.md`](phase2/P2-C_SEC-1_mtls-provenance.md) |
| 4 | **P2-D** · Signing Gateway (Guarded Mode) | 2 | [`phase2/P2-D_SEC-1_signer-guarded.md`](phase2/P2-D_SEC-1_signer-guarded.md) |
| 5 | **P4-F** · Documentation | 4 | [`phase4/P4-F_SEC-1_docs.md`](phase4/P4-F_SEC-1_docs.md) |

### SEC-2: Approval Chain Integrity

| # | Task | Phase | File |
| --- | --- | --- | --- |
| 1 | **P0-D** · Signing & Keys | 0 | [`phase0/P0-D_SEC-2_signing-keys.md`](phase0/P0-D_SEC-2_signing-keys.md) |
| 2 | **P1-B** · Payroll Service & Event Review | 1 | [`phase1/P1-B_SEC-2_payroll-emitters.md`](phase1/P1-B_SEC-2_payroll-emitters.md) |
| 3 | **P2-B** · Policies, State Machine & Deduplication | 2 | [`phase2/P2-B_SEC-2_state-machine.md`](phase2/P2-B_SEC-2_state-machine.md) |
| 4 | **P4-F** · Documentation | 4 | [`phase4/P4-F_SEC-1_docs.md`](phase4/P4-F_SEC-1_docs.md) |

### SEC-3: Containment & Auditing

| # | Task | Phase | File |
| --- | --- | --- | --- |
| 1 | **P0-E** · Database Schema | 0 | [`phase0/P0-E_SEC-3_db-schema.md`](phase0/P0-E_SEC-3_db-schema.md) |
| 2 | **P1-D** · Hash-Chained Audit Log | 1 | [`phase1/P1-D_SEC-3_audit-log.md`](phase1/P1-D_SEC-3_audit-log.md) |
| 3 | **P1-E** · Circuit Breaker (Static Thresholds) | 1 | [`phase1/P1-E_SEC-3_breaker-static.md`](phase1/P1-E_SEC-3_breaker-static.md) |
| 4 | **P2-F** · Sensitive Ops, Review Queue & Breaker Integration | 2 | [`phase2/P2-F_SEC-3_sensitive-review.md`](phase2/P2-F_SEC-3_sensitive-review.md) |
| 5 | **P3-D** · Dynamic Breaker Thresholds & Scenario 7 | 3 | [`phase3/P3-D_SEC-3_breaker-dynamic.md`](phase3/P3-D_SEC-3_breaker-dynamic.md) |
| 6 | **P4-C** · Performance Benchmark with Locust | 4 | [`phase4/P4-C_SEC-3_bench.md`](phase4/P4-C_SEC-3_bench.md) |

### AI-1: Data, Simulation & Dashboard

| # | Task | Phase | File |
| --- | --- | --- | --- |
| 1 | **P0-F** · Bank Seed Data | 0 | [`phase0/P0-F_AI-1_seed-data.md`](phase0/P0-F_AI-1_seed-data.md) |
| 2 | **P1-F** · Simulated Days Generator ⚠️ Strict Deadline Tonight | 1 | [`phase1/P1-F_AI-1_offline-generator.md`](phase1/P1-F_AI-1_offline-generator.md) |
| 3 | **P2-J** · Dashboard Skeleton | 2 | [`phase2/P2-J_AI-1_dashboard-v1.md`](phase2/P2-J_AI-1_dashboard-v1.md) |
| 4 | **P3-E** · Attack Data for Scenarios 6 & 9 | 3 | [`phase3/P3-E_AI-1_scenario-data.md`](phase3/P3-E_AI-1_scenario-data.md) |
| 5 | **P4-D** · Finalize Dashboard | 4 | [`phase4/P4-D_AI-1_dashboard-final.md`](phase4/P4-D_AI-1_dashboard-final.md) |
| 6 | **P5-B** · Backup Video Recording | 5 | [`phase5/P5-B_AI-1_video.md`](phase5/P5-B_AI-1_video.md) |

### AI-2: Markov Model

| # | Task | Phase | File |
| --- | --- | --- | --- |
| 1 | **P0-G** · Manual Sample Event Fixtures | 0 | [`phase0/P0-G_AI-2_sample-fixtures.md`](phase0/P0-G_AI-2_sample-fixtures.md) |
| 2 | **P1-G** · Event Tokens & Markov v1 | 1 | [`phase1/P1-G_AI-2_markov-v1.md`](phase1/P1-G_AI-2_markov-v1.md) |
| 3 | **P2-G** · Train Markov on Real Data | 2 | [`phase2/P2-G_AI-2_markov-real.md`](phase2/P2-G_AI-2_markov-real.md) |
| 4 | **P3-A** · Finalize Markov Handoff | 3 | [`phase3/P3-A_AI-2_markov-final.md`](phase3/P3-A_AI-2_markov-final.md) |
| 5 | **P4-G** · Clean-Machine Run from Scratch | 4 | [`phase4/P4-G_AI-2_clean-run.md`](phase4/P4-G_AI-2_clean-run.md) |

### AI-3: Isolation Forest & Evaluation

| # | Task | Phase | File |
| --- | --- | --- | --- |
| 1 | **P0-H** · Anomaly Interface & Dummy Implementation | 0 | [`phase0/P0-H_AI-3_anomaly-interface.md`](phase0/P0-H_AI-3_anomaly-interface.md) |
| 2 | **P1-H** · Features & Isolation Forest v1 | 1 | [`phase1/P1-H_AI-3_iforest-v1.md`](phase1/P1-H_AI-3_iforest-v1.md) |
| 3 | **P2-H** · Train Isolation Forest & Baselines File | 2 | [`phase2/P2-H_AI-3_iforest-baselines.md`](phase2/P2-H_AI-3_iforest-baselines.md) |
| 4 | **P3-B** · Combine Models, Tune Threshold & Connect to Guard | 3 | [`phase3/P3-B_AI-3_combined-thresholds.md`](phase3/P3-B_AI-3_combined-thresholds.md) |
| 5 | **P3-C** · Evaluation & Scenario Tests 6, 9 & 10 | 3 | [`phase3/P3-C_AI-3_eval-scenarios.md`](phase3/P3-C_AI-3_eval-scenarios.md) |
| 6 | **P4-E** · Numbers Consistency Check | 4 | [`phase4/P4-E_AI-3_numbers-consistency.md`](phase4/P4-E_AI-3_numbers-consistency.md) |

## By Phase

### Phase 0: Shared Foundation (November 21, 08:30 to 12:00) · Gate G0

- **P0-A** · Repo Skeleton (M0) · SEC-4 (Thaer) → [`phase0/P0-A_SEC-4_repo-skeleton.md`](phase0/P0-A_SEC-4_repo-skeleton.md)
- **P0-B** · Shared Contracts File · SEC-4 (Thaer) → [`phase0/P0-B_SEC-4_contracts.md`](phase0/P0-B_SEC-4_contracts.md)
- **P0-C** · Local Certificates · SEC-1 → [`phase0/P0-C_SEC-1_certs.md`](phase0/P0-C_SEC-1_certs.md)
- **P0-D** · Signing & Keys · SEC-2 → [`phase0/P0-D_SEC-2_signing-keys.md`](phase0/P0-D_SEC-2_signing-keys.md)
- **P0-E** · Database Schema · SEC-3 → [`phase0/P0-E_SEC-3_db-schema.md`](phase0/P0-E_SEC-3_db-schema.md)
- **P0-F** · Bank Seed Data · AI-1 → [`phase0/P0-F_AI-1_seed-data.md`](phase0/P0-F_AI-1_seed-data.md)
- **P0-G** · Manual Sample Event Fixtures · AI-2 → [`phase0/P0-G_AI-2_sample-fixtures.md`](phase0/P0-G_AI-2_sample-fixtures.md)
- **P0-H** · Anomaly Interface & Dummy Implementation · AI-3 → [`phase0/P0-H_AI-3_anomaly-interface.md`](phase0/P0-H_AI-3_anomaly-interface.md)

### Phase 1: Mock Bank & Data (November 21, 12:00 to 22:00) · Gate G1

- **P1-A** · Bank Services & Event Logger (M1) · SEC-4 (Thaer) → [`phase1/P1-A_SEC-4_bank-services.md`](phase1/P1-A_SEC-4_bank-services.md)
- **P1-B** · Payroll Service & Event Review · SEC-2 → [`phase1/P1-B_SEC-2_payroll-emitters.md`](phase1/P1-B_SEC-2_payroll-emitters.md)
- **P1-C** · Signing Gateway (Legacy Mode) · SEC-1 → [`phase1/P1-C_SEC-1_signer-legacy.md`](phase1/P1-C_SEC-1_signer-legacy.md)
- **P1-D** · Hash-Chained Audit Log · SEC-3 → [`phase1/P1-D_SEC-3_audit-log.md`](phase1/P1-D_SEC-3_audit-log.md)
- **P1-E** · Circuit Breaker (Static Thresholds) · SEC-3 → [`phase1/P1-E_SEC-3_breaker-static.md`](phase1/P1-E_SEC-3_breaker-static.md)
- **P1-F** · Simulated Days Generator ⚠️ Strict Deadline Tonight · AI-1 → [`phase1/P1-F_AI-1_offline-generator.md`](phase1/P1-F_AI-1_offline-generator.md)
- **P1-G** · Event Tokens & Markov v1 · AI-2 → [`phase1/P1-G_AI-2_markov-v1.md`](phase1/P1-G_AI-2_markov-v1.md)
- **P1-H** · Features & Isolation Forest v1 · AI-3 → [`phase1/P1-H_AI-3_iforest-v1.md`](phase1/P1-H_AI-3_iforest-v1.md)

### Phase 2: Attack & Deterministic Guard (November 21 night to November 22 14:00) · Gate G2

- **P2-A** · Rogue Container & Attack Baseline · SEC-4 (Thaer) → [`phase2/P2-A_SEC-4_rogue-baseline.md`](phase2/P2-A_SEC-4_rogue-baseline.md)
- **P2-B** · Policies, State Machine & Deduplication · SEC-2 → [`phase2/P2-B_SEC-2_state-machine.md`](phase2/P2-B_SEC-2_state-machine.md)
- **P2-C** · mTLS & Provenance · SEC-1 → [`phase2/P2-C_SEC-1_mtls-provenance.md`](phase2/P2-C_SEC-1_mtls-provenance.md)
- **P2-D** · Signing Gateway (Guarded Mode) · SEC-1 → [`phase2/P2-D_SEC-1_signer-guarded.md`](phase2/P2-D_SEC-1_signer-guarded.md)
- **P2-E** · Guard API & Decision Logic · SEC-4 (Thaer) → [`phase2/P2-E_SEC-4_guard-api-decision.md`](phase2/P2-E_SEC-4_guard-api-decision.md)
- **P2-F** · Sensitive Ops, Review Queue & Breaker Integration · SEC-3 → [`phase2/P2-F_SEC-3_sensitive-review.md`](phase2/P2-F_SEC-3_sensitive-review.md)
- **P2-G** · Train Markov on Real Data · AI-2 → [`phase2/P2-G_AI-2_markov-real.md`](phase2/P2-G_AI-2_markov-real.md)
- **P2-H** · Train Isolation Forest & Baselines File · AI-3 → [`phase2/P2-H_AI-3_iforest-baselines.md`](phase2/P2-H_AI-3_iforest-baselines.md)
- **P2-J** · Dashboard Skeleton · AI-1 → [`phase2/P2-J_AI-1_dashboard-v1.md`](phase2/P2-J_AI-1_dashboard-v1.md)

### Phase 3: AI Integration (November 22, 14:00 to 23:00) · Gate G3

- **P3-A** · Finalize Markov Handoff · AI-2 → [`phase3/P3-A_AI-2_markov-final.md`](phase3/P3-A_AI-2_markov-final.md)
- **P3-B** · Combine Models, Tune Threshold & Connect to Guard · AI-3 → [`phase3/P3-B_AI-3_combined-thresholds.md`](phase3/P3-B_AI-3_combined-thresholds.md)
- **P3-C** · Evaluation & Scenario Tests 6, 9 & 10 · AI-3 → [`phase3/P3-C_AI-3_eval-scenarios.md`](phase3/P3-C_AI-3_eval-scenarios.md)
- **P3-D** · Dynamic Breaker Thresholds & Scenario 7 · SEC-3 → [`phase3/P3-D_SEC-3_breaker-dynamic.md`](phase3/P3-D_SEC-3_breaker-dynamic.md)
- **P3-E** · Attack Data for Scenarios 6 & 9 · AI-1 → [`phase3/P3-E_AI-1_scenario-data.md`](phase3/P3-E_AI-1_scenario-data.md)
- **P3-F** · Integration Review · SEC-4 (Thaer) → [`phase3/P3-F_SEC-4_integration-review.md`](phase3/P3-F_SEC-4_integration-review.md)

### Phase 4: Full Verification & Numbers (November 23) · Gate G4

- **P4-A** · Guarded Attack & Report · SEC-4 (Thaer) → [`phase4/P4-A_SEC-4_guarded-report.md`](phase4/P4-A_SEC-4_guarded-report.md)
- **P4-B** · Red Team Attempts Against Guard · SEC-4 (Thaer) → [`phase4/P4-B_SEC-4_red-team.md`](phase4/P4-B_SEC-4_red-team.md)
- **P4-C** · Performance Benchmark with Locust · SEC-3 → [`phase4/P4-C_SEC-3_bench.md`](phase4/P4-C_SEC-3_bench.md)
- **P4-D** · Finalize Dashboard · AI-1 → [`phase4/P4-D_AI-1_dashboard-final.md`](phase4/P4-D_AI-1_dashboard-final.md)
- **P4-E** · Numbers Consistency Check · AI-3 → [`phase4/P4-E_AI-3_numbers-consistency.md`](phase4/P4-E_AI-3_numbers-consistency.md)
- **P4-F** · Documentation · SEC-1 & SEC-2 → [`phase4/P4-F_SEC-1_docs.md`](phase4/P4-F_SEC-1_docs.md)
- **P4-G** · Clean-Machine Run from Scratch · AI-2 → [`phase4/P4-G_AI-2_clean-run.md`](phase4/P4-G_AI-2_clean-run.md)

### Phase 5: Demo (November 24) · Gate —

- **P5-A** · Demo Script & `make demo` · SEC-4 (Thaer) → [`phase5/P5-A_SEC-4_demo.md`](phase5/P5-A_SEC-4_demo.md)
- **P5-B** · Backup Video Recording · AI-1 → [`phase5/P5-B_AI-1_video.md`](phase5/P5-B_AI-1_video.md)
