# Agent Role Card: `AI-1` (Data, Simulation, Dashboard & Video)

> **Human orchestrator:** `thaer` · **Scope:** Build realistic Jordanian bank data (14 days), live traffic generator, attack data for Scenarios 6 & 9, Arabic RTL Streamlit dashboard, and backup video recording prep.
> **Master guide:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md) · **Original source:** [`plan/tema-tasks/TASKS.md`](../../../plan/tema-tasks/TASKS.md)

---

## 1. Files Owned by This Role (Unified & Updated List)

**Existing files `[STUB]` or `[DONE base]`:**
- `simulator/offline_generator.py`, `simulator/normal_day.py`, `simulator/attacks/scenarios.py`
- `dashboard/app.py`, `dashboard/Dockerfile`

**New files required by `P*.md` tasks `[CREATE]`:**
- `simulator/seed_data.py`, `simulator/common.py`, `simulator/distributions.py` (`P0-F`, `P1-F`)
- `dashboard/components/*.py` (`P2-J`, `P4-D`)
- `notebooks/data_check.ipynb` or `scripts/plot_sim.py` + `docs/figures/*` (`P1-F`)
- `scripts/record_demo.md` (`P5-B`) + `docs/demo.mp4` (Git LFS or external link — do not commit as a large raw binary)
- `tests/unit/test_seed.py`, `tests/unit/test_generator.py`, `tests/unit/test_scenario_generators.py`
- Local outputs (gitignored): `data/seed/*.json`, `data/sim/day_01..14.parquet`, `data/sim/meta.json`

**Shared-file entries `[ENTRY]`:**
- `docker-compose.yml`: `dashboard` entry (in `P2-J` — **update port from `8501:8000` to `8501:8501`** and healthcheck to `http://localhost:8501/_stcore/health`) and `simulator` entry (profile `sim`).
- `Makefile`: `sim` target (coordinate with `thaer` / `SEC-4`).

**Forbidden `[FORBIDDEN]`:** `guard/*` (including `guard/anomaly/*` — owned by `AI-2`/`AI-3`), `bank/*`, `infra/*`, `simulator/attacks/binance_replay.py`, `simulator/attacks/rogue/*`, `scripts/{pin_images,verify_audit,run_baseline,run_guarded,report,demo,bench}.py`.

---

## 2. Task Sequence (In Order)

| Phase | Task | Title | Branch | Depends On | Prompt File |
| --- | --- | --- | --- | --- | --- |
| 0 | `P0-F` | Bank seed data (`seed_data.py`) | `ai1/seed` | `P0-B` | [`P0-F`](../../../plan/tasks/phase0/P0-F_AI-1_seed-data.md) |
| 1 | `P1-F` ⚠️ | Simulated days generator (14 days) — **Critical Path!** | `ai1/generator` | `P0-F` | [`P1-F`](../../../plan/tasks/phase1/P1-F_AI-1_offline-generator.md) |
| 2 | `P2-J` | Monitoring dashboard skeleton (`dashboard v1`) | `ai1/dashboard` | `P1-A`, `P1-C` (`P2-E` for `/decisions`) | [`P2-J`](../../../plan/tasks/phase2/P2-J_AI-1_dashboard-v1.md) |
| 3 | `P3-E` | Attack data for Scenarios 6 & 9 | `ai1/scenario-data` | `P1-F` | [`P3-E`](../../../plan/tasks/phase3/P3-E_AI-1_scenario-data.md) |
| 4 | `P4-D` | Finalize monitoring dashboard | `ai1/dashboard-final` | `P2-J`, `P2-F`, `P3-D` | [`P4-D`](../../../plan/tasks/phase4/P4-D_AI-1_dashboard-final.md) |
| 5 | `P5-B` | Prepare backup video recording | `ai1/video` | `P5-A` | [`P5-B`](../../../plan/tasks/phase5/P5-B_AI-1_video.md) |

---

## 3. Handoffs & Interfaces with Other Roles

- **Receives from:** `SEC-4` (`bank/common/contracts.py`, `GET /decisions?since=`, `P5-A` demo script), `SEC-3` (review queue and breaker reset endpoints for `P4-D`).
- **Delivers to:**
  - `AI-2` & `AI-3`: `data/sim/day_01..14.parquet` + `meta.json` (unblocks `P2-G` and `P2-H`).
  - `AI-3`: `simulator/attacks/scenarios.py` for Scenarios 6 & 9 (unblocks `P3-C`).
  - `thaer`: Final `dashboard/` + backup video.

---

## 4. Role-Specific Notes for `AI-1`

1. **Seed data specs (`P0-F`):** 2,000 accounts, 5,000 beneficiaries with Jordanian IBANs (`JO\d{2}[A-Z]{4}\d{22}`), 60 employees (30 makers, 25 checkers, 5 reviewers), each maker normally paired with 2–3 fixed checkers (essential for Scenario 9), and 20 beneficiaries flagged `is_attacker=true` (for loss accounting only — never visible to the guard).
2. **Exact `CONTRACTS.md` §2 compliance:** All columns without `sig` + `is_attack` (`bool`, always `false` on normal days), `amount_jod` 3-decimal string, `ts` as `datetime64[ns, UTC]`, `payload` as JSON string.
3. **Determinism & speed:** `--days 14 --seed 42` finishes in under 5 minutes and produces identical output every run, with zero ordering or maker/checker violations.
4. **Arabic RTL UI:** Streamlit dashboard refreshing every second, showing "Amount stolen" and "Amount protected" counters, circuit breaker status with two-operator reset buttons, review queue, and audit chain `head hash`.

---

## 5. Quick Agent Launch Template

```text
Role: AI-1 (Seed Data, 14-Day Generator, Live Traffic, Scenario 6/9 Data, RTL Dashboard, Video)
Instructor: docs/plans/AI_AGENT_INSTRUCTOR.md
Role spec: docs/plans/roles/role-ai1-data-dashboard.md
Task: [TASK_ID] — read plan/tasks/phase[N]/[TASK_FILE].md and docs/plans/phases/phase-[N]-*.md
Branch: [BRANCH]
Follow Plan -> wait for "go" -> Implement -> Ruff & Verify -> Final Report.
```
