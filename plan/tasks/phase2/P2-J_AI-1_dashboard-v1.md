# P2-J · Dashboard Skeleton

| | |
| --- | --- |
| **Responsible Member** | AI-1 |
| **Phase** | 2: Attack & Deterministic Guard (November 21 night to November 22 14:00) |
| **Gate** | G2 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `ai1/dashboard` |
| **Depends On** | P1-A, P1-C, and `/decisions` from P2-E once merged |

---

## 1. Before You Start

- [ ] **P1-A** · Bank Services & Event Logger (M1) (SEC-4 (Thaer)) is merged into `main`. File: `phase1/P1-A_SEC-4_bank-services.md`
- [ ] **P1-C** · Signing Gateway (Legacy Mode) (SEC-1) is merged into `main`. File: `phase1/P1-C_SEC-1_signer-legacy.md`
- [ ] **P2-E** · Guard API & Decision Logic (SEC-4 (Thaer)) is merged into `main`. File: `phase2/P2-E_SEC-4_guard-api-decision.md`
- [ ] Note: P1-A, P1-C, and `/decisions` from P2-E once merged
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b ai1/dashboard
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P2-J: Dashboard Skeleton`. Include the agent summary and any requests for other members in the description.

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

Task (AI-1, files you own: dashboard/app.py, dashboard/components/*.py, dashboard/Dockerfile,
docker-compose.yml entry for dashboard):

Build a Streamlit dashboard (no internet required at runtime). Auto-refresh every 1 s
(streamlit autorefresh via st.rerun with a timer, no external component that needs internet).
Version 1 (this task):
- Mode banner: "Mode: Unguarded" (red) or "Mode: Guarded" (green) from env SIGNER_MODE.
- Big counters: "Stolen amount" (signer /stats loss_jod), "Protected amount"
  (sum of amounts in BLOCK/FREEZE decisions), "Total operations".
- Live table of the last 50 decisions from guard GET /decisions (time, service, channel, amount,
  decision colored ALLOW green / HOLD amber / BLOCK red / FREEZE dark red, reason).
  If the guard is not running (legacy mode), show the last 50 ledger rows instead.
Read-only DB access with the dashboard_ro role. Format amounts as JOD with thousands separators.

Verify: make up && open http://localhost:8501 while normal_day.py runs; take a screenshot to
docs/figures/dashboard_v1.png.
```

## 4. Verification (Run It Yourself)

```bash
make up && open http://localhost:8501 while normal_day.py runs; take a screenshot to
docs/figures/dashboard_v1.png.
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- **P4-D** · Finalize Dashboard (AI-1)

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
