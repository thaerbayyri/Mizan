# P4-D · Finalize Dashboard

| | |
| --- | --- |
| **Responsible Member** | AI-1 |
| **Phase** | 4: Full Verification & Numbers (November 23) |
| **Gate** | G4 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `ai1/dashboard-final` |
| **Depends On** | P2-J, P2-F, P3-D |

---

## 1. Before You Start

- [ ] **P2-J** · Dashboard Skeleton (AI-1) is merged into `main`. File: `phase2/P2-J_AI-1_dashboard-v1.md`
- [ ] **P2-F** · Sensitive Ops, Review Queue & Breaker Integration (SEC-3) is merged into `main`. File: `phase2/P2-F_SEC-3_sensitive-review.md`
- [ ] **P3-D** · Dynamic Breaker Thresholds & Scenario 7 (SEC-3) is merged into `main`. File: `phase3/P3-D_SEC-3_breaker-dynamic.md`
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b ai1/dashboard-final
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P4-D: Finalize Dashboard`. Include the agent summary and any requests for other members in the description.

## 3. Prompt

```text
You are working on "Flow Guard", a hackathon prototype: an independent
guard service in front of a bank signing gateway that only allows signing when the payment
went through every approval step in order, comes from a trusted service running an approved
image, is within velocity limits, and does not look anomalous.

Before doing anything, read these files fully:
- docs/SPEC.md          (full technical specification — the source of truth)
- docs/CONTRACTS.md     (frozen interfaces between teams — never change them)
- docs/TEAM_TASKS.md    (who owns which file)

Rules:
1. Only create or modify the files listed under "Files you own" in my task. If you need a change
   in a file owned by someone else, STOP and tell me exactly what change is needed instead of
   making it. You may read any file.
2. Never change docs/CONTRACTS.md. If the contract seems wrong, stop and explain why.
3. Python 3.11, type hints everywhere, pydantic v2, small pure functions for rules, ruff clean.
4. Every random process takes --seed (default 42) and is deterministic.
5. Never commit secrets: keys and certs go to infra/secrets/ (gitignored).
6. Every new reason code gets Arabic and English text in guard/reasons.py — if you don't own that
   file, list the codes you need in your final summary.
7. Write tests together with the code. Tests must not require Docker unless marked
   @pytest.mark.integration.
8. First reply with a short plan (files, functions, tests) and wait for my "go".
   After implementing: run `ruff check . && ruff format --check .` and the tests listed under
   "Verify", fix failures, then give me a summary with: files changed, how to run, what is
   left, and any request for other team members.
9. Commit in small logical commits. Message format: "<area>: <what>". Do not push to main.

---
MY TASK:

Task (AI-1, files you own: dashboard/*):

Complete the dashboard for the live demo:
- Circuit breaker panel: per channel + global level with colors and the reason; two-person
  reset form (operator id 1, operator id 2) calling POST /breaker/reset twice.
- Review queue: pending HOLDs with reasons; approve/reject with reviewer id.
- Audit panel: head hash, row count, button "Verify Audit Log Integrity" running the verify logic
  (call scripts/verify_audit.py as a module) and showing OK or the broken row.
- Live loss chart over time (loss_jod per second) — this is the key visual of the demo:
  in legacy mode it climbs steeply; in guarded mode it stays flat.
- Decision rate chart by type.
- "Demo controls" sidebar hidden behind env DEMO_CONTROLS=1: buttons to start normal traffic,
  start the attack, toggle mode (these call make targets via subprocess).
Everything must work offline. Test at 1280×720 (projector resolution).

Verify: run make demo-dry (or manually: normal traffic + attack in both modes) and save
screenshots docs/figures/dashboard_legacy.png and dashboard_guarded.png.
```

## 4. Verification (Run It Yourself)

```bash
run make demo-dry (or manually: normal traffic + attack in both modes) and save
screenshots docs/figures/dashboard_legacy.png and dashboard_guarded.png.
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- No task depends directly on this one. Notify lead SEC-4 upon merge.

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
