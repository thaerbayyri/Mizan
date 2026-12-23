# Phase 5 · Live Demo & Backup Video (`Phase 5`)

> **Goal:** Prepare a cohesive **3-minute** live demo that runs with a single command (`make demo` / `python scripts/demo.py`), plus an instant recovery plan and a recorded backup video.
> **Reference:** [`docs/BUILD_SEQUENCE.md`](../../BUILD_SEQUENCE.md) · **Log:** [`docs/GATES.md`](../../GATES.md) · **Guide:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md)
> **Current status:** `PENDING` (starts after `G4` closes)

---

## 1. Prerequisites Before Launch

- [ ] **Gate `G4` = `PASS`** in [`docs/GATES.md`](../../GATES.md).
- [ ] `results/metrics.md` and `dashboard/` are final and passing.
- [ ] `docker compose --profile attack build` is complete and tested offline.

---

## 2. Agent Spawn Waves

```mermaid
flowchart LR
    G4["Gate G4 PASS"] --> A["Wave 1: P5-A · SEC-4 (scripts/demo.py + docs/DEMO.md)"]
    A --> R["Two full timed rehearsals (thaer)"]
    R --> B["Wave 2: P5-B · AI-1 (record_demo.md + docs/demo.mp4)"]
```

| Wave | Task | Title | Role | Branch | Depends On | Prompt File |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `P5-A` | Demo script & `make demo` command | [`SEC-4`](../roles/role-sec4-lead-integration.md) | `sec4/demo` | `G4` | [`P5-A`](../../../plan/tasks/phase5/P5-A_SEC-4_demo.md) |
| 2 | `P5-B` | Backup video recording guide & capture | [`AI-1`](../roles/role-ai1-data-dashboard.md) | `ai1/video` | `P5-A` | [`P5-B`](../../../plan/tasks/phase5/P5-B_AI-1_video.md) |

---

## 3. Live Demo Story (3 Minutes — `scripts/demo.py`)

| Step | What Happens | What the Audience Sees |
| --- | --- | --- |
| 1 | Reset state (ledger/audit/breaker), start normal traffic, open dashboard | Stable normal traffic at `http://localhost:8501` |
| 2 | `legacy` mode: run `binance_replay` for 45 seconds | **"Amount stolen"** counter climbs into the millions |
| 3 | Stop, switch to `guarded` mode, replay the same attack | First request blocked immediately (**"Untrusted source"**), then multi-channel `FREEZE`, loss ~`0` |
| 4 | Run `verify_audit.py` and show `results/metrics.md` | Audit chain intact + 12-scenario table and 4 metrics |

---

## 4. Project Completion Criteria

- [ ] `python scripts/demo.py` (or `make demo`) runs smoothly twice in a row with per-step timing (`Ctrl-C` stops everything safely).
- [ ] `docs/DEMO.md` covers: exact script, timing, recovery steps (switch to `docs/demo.mp4`), and expected judge questions with answers from `SPEC.md`.
- [ ] Backup video is recorded and tested (do not commit as a large binary unless using Git LFS or an external link).
- [ ] `ruff check .` is clean and no secrets are in git.
- [ ] `thaer` is ready to explain every layer in one minute!
