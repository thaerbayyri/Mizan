# thaer tasks

**Role:** Cybersecurity  
**Tracks:** SEC-4  
Team lead. Reviews and integrates everyone's PRs; owns docs/CONTRACTS.md change approvals.

Do tasks in the order below; do not start one before its dependencies are merged to `main`. Each task file holds the full ready-to-paste prompt, verify commands and who is waiting on it. Use `ROLE_PROMPT.md` first.


## SEC-4: team lead: contracts, bank services, attacks, guard API and decision, integration, red team, demo

Owned files: bank/payments_svc.py, bank/approvals_svc.py, bank/limits_svc.py, bank/common/{clients,config,clock,contracts}.py, guard/api.py, guard/decision.py, guard/reasons.py, simulator/attacks/, scripts/run_baseline.py, scripts/run_guarded.py, scripts/report.py, docs/CONTRACTS.md

| # | Task | Phase | Branch | Depends on | File |
| --- | --- | --- | --- | --- | --- |
| 1 | **P0-A** هيكل المستودع (M0) | 0 | `main` مباشرة، لأن المستودع لم يُنشأ بعد. هذا الاستثناء الوحيد | لا شيء | [`phase0/P0-A_SEC-4_repo-skeleton.md`](../tasks/phase0/P0-A_SEC-4_repo-skeleton.md) |
| 2 | **P0-B** ملف العقود المشتركة | 0 | `sec4/contracts` | P0-A، واجتماع العقود الذي يستغرق 30 دقيقة | [`phase0/P0-B_SEC-4_contracts.md`](../tasks/phase0/P0-B_SEC-4_contracts.md) |
| 3 | **P1-A** خدمات البنك ومسجّل الأحداث (M1) | 1 | `sec4/bank` | G0 (التوقيع P0-D، والمخطط P0-E) | [`phase1/P1-A_SEC-4_bank-services.md`](../tasks/phase1/P1-A_SEC-4_bank-services.md) |
| 4 | **P2-A** الحاوية الدخيلة وخط الأساس للهجوم | 2 | `sec4/attack` | G1 | [`phase2/P2-A_SEC-4_rogue-baseline.md`](../tasks/phase2/P2-A_SEC-4_rogue-baseline.md) |
| 5 | **P2-E** واجهة الحارس ومنطق القرار | 2 | `sec4/guard-api` | P2-B، و`provenance.py` من P2-C، وP1-D، وP1-E، وP0-H | [`phase2/P2-E_SEC-4_guard-api-decision.md`](../tasks/phase2/P2-E_SEC-4_guard-api-decision.md) |
| 6 | **P3-F** مراجعة الدمج | 3 | `sec4/integration` | P3-B، P3-D | [`phase3/P3-F_SEC-4_integration-review.md`](../tasks/phase3/P3-F_SEC-4_integration-review.md) |
| 7 | **P4-A** الهجوم مع الحارس والتقرير | 4 | `sec4/report` | G3 | [`phase4/P4-A_SEC-4_guarded-report.md`](../tasks/phase4/P4-A_SEC-4_guarded-report.md) |
| 8 | **P4-B** محاولات كسر الحارس | 4 | `sec4/red-team` | G3 | [`phase4/P4-B_SEC-4_red-team.md`](../tasks/phase4/P4-B_SEC-4_red-team.md) |
| 9 | **P5-A** نص العرض وأمر `make demo` | 5 | `sec4/demo` | G4 | [`phase5/P5-A_SEC-4_demo.md`](../tasks/phase5/P5-A_SEC-4_demo.md) |
