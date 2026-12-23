# tema tasks

**Role:** Computer Science with AI support  
**Tracks:** AI-1  
Also acts as AI helper: supports jodi on AI-2/AI-3 (data prep, evaluation, review) through PRs or requests, without editing files jodi owns.

Do tasks in the order below; do not start one before its dependencies are merged to `main`. Each task file holds the full ready-to-paste prompt, verify commands and who is waiting on it. Use `ROLE_PROMPT.md` first.


## AI-1: data, simulation, dashboard, demo video

Owned files: simulator/normal_day.py, simulator/offline_generator.py, dashboard/, seed data (data/sim)

| # | Task | Phase | Branch | Depends on | File |
| --- | --- | --- | --- | --- | --- |
| 1 | **P0-F** Bank seed data | 0 | `ai1/seed` | P0-B | [`phase0/P0-F_AI-1_seed-data.md`](../tasks/phase0/P0-F_AI-1_seed-data.md) |
| 2 | **P1-F** Simulated days generator ⚠️ Critical deadline tonight | 1 | `ai1/generator` | P0-F | [`phase1/P1-F_AI-1_offline-generator.md`](../tasks/phase1/P1-F_AI-1_offline-generator.md) |
| 3 | **P2-J** Monitoring dashboard skeleton | 2 | `ai1/dashboard` | P1-A, P1-C, and `/decisions` from P2-E when merged | [`phase2/P2-J_AI-1_dashboard-v1.md`](../tasks/phase2/P2-J_AI-1_dashboard-v1.md) |
| 4 | **P3-E** Attack data for Scenarios 6 and 9 | 3 | `ai1/scenario-data` | P1-F | [`phase3/P3-E_AI-1_scenario-data.md`](../tasks/phase3/P3-E_AI-1_scenario-data.md) |
| 5 | **P4-D** Finalize monitoring dashboard | 4 | `ai1/dashboard-final` | P2-J, P2-F, P3-D | [`phase4/P4-D_AI-1_dashboard-final.md`](../tasks/phase4/P4-D_AI-1_dashboard-final.md) |
| 6 | **P5-B** Backup video recording setup | 5 | `ai1/video` | P5-A | [`phase5/P5-B_AI-1_video.md`](../tasks/phase5/P5-B_AI-1_video.md) |

## AI help (jodi's tracks)

Support jodi on AI-2/AI-3: prepare data checks, review evaluation results, cross-check numbers. Ask jodi before touching `guard/anomaly/*`.
