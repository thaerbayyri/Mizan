# jodi tasks

**Role:** AI  
**Tracks:** AI-2, AI-3  


Do tasks in the order below; do not start one before its dependencies are merged to `main`. Each task file holds the full ready-to-paste prompt, verify commands and who is waiting on it. Use `ROLE_PROMPT.md` first.


## AI-2: Markov sequence model

Owned files: guard/anomaly/markov.py and its tests

| # | Task | Phase | Branch | Depends on | File |
| --- | --- | --- | --- | --- | --- |
| 1 | **P0-G** Manual event sample fixtures | 0 | `ai2/fixtures` | P0-B | [`phase0/P0-G_AI-2_sample-fixtures.md`](../tasks/phase0/P0-G_AI-2_sample-fixtures.md) |
| 2 | **P1-G** Event tokens and Markov v1 | 1 | `ai2/markov` | P0-G | [`phase1/P1-G_AI-2_markov-v1.md`](../tasks/phase1/P1-G_AI-2_markov-v1.md) |
| 3 | **P2-G** Train Markov on real data | 2 | `ai2/markov-real` | P1-F (simulated data) | [`phase2/P2-G_AI-2_markov-real.md`](../tasks/phase2/P2-G_AI-2_markov-real.md) |
| 4 | **P3-A** Final Markov handoff | 3 | `ai2/markov-final` | P2-G | [`phase3/P3-A_AI-2_markov-final.md`](../tasks/phase3/P3-A_AI-2_markov-final.md) |
| 5 | **P4-G** Clean-machine run from scratch | 4 | `ai2/clean-run` | G3 | [`phase4/P4-G_AI-2_clean-run.md`](../tasks/phase4/P4-G_AI-2_clean-run.md) |

## AI-3: Isolation Forest, thresholds, evaluation, numbers consistency

Owned files: guard/anomaly/__init__.py, stub.py, iforest.py, features.py, train.py, thresholds/baselines outputs

| # | Task | Phase | Branch | Depends on | File |
| --- | --- | --- | --- | --- | --- |
| 1 | **P0-H** Anomaly model interface and stub | 0 | `ai3/interface` | P0-B | [`phase0/P0-H_AI-3_anomaly-interface.md`](../tasks/phase0/P0-H_AI-3_anomaly-interface.md) |
| 2 | **P1-H** Features and Isolation Forest v1 | 1 | `ai3/iforest` | P0-G, P0-H | [`phase1/P1-H_AI-3_iforest-v1.md`](../tasks/phase1/P1-H_AI-3_iforest-v1.md) |
| 3 | **P2-H** Train Isolation Forest and baselines file | 2 | `ai3/iforest-real` | P1-F (simulated data) | [`phase2/P2-H_AI-3_iforest-baselines.md`](../tasks/phase2/P2-H_AI-3_iforest-baselines.md) |
| 4 | **P3-B** Fusion, threshold calibration, and guard wiring | 3 | `ai3/combined` | P3-A, P2-H | [`phase3/P3-B_AI-3_combined-thresholds.md`](../tasks/phase3/P3-B_AI-3_combined-thresholds.md) |
| 5 | **P3-C** Evaluation and tests for Scenarios 6, 9, and 10 | 3 | `ai3/eval` | P3-B, P3-E | [`phase3/P3-C_AI-3_eval-scenarios.md`](../tasks/phase3/P3-C_AI-3_eval-scenarios.md) |
| 6 | **P4-E** Numbers consistency | 4 | `ai3/numbers` | P4-A | [`phase4/P4-E_AI-3_numbers-consistency.md`](../tasks/phase4/P4-E_AI-3_numbers-consistency.md) |
