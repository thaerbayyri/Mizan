# P1-F · Simulated Days Generator ⚠️ Strict Deadline Tonight

| | |
| --- | --- |
| **Responsible Member** | AI-1 |
| **Phase** | 1: Mock Bank & Data (November 21, 12:00 to 22:00) |
| **Gate** | G1 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `ai1/generator` |
| **Depends On** | P0-F |

---

## 1. Before You Start

- [ ] **P0-F** · Bank Seed Data (AI-1) is merged into `main`. File: `phase0/P0-F_AI-1_seed-data.md`
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b ai1/generator
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P1-F: Simulated Days Generator`. Include the agent summary and any requests for other members in the description.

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

Task (AI-1, files you own: simulator/offline_generator.py, simulator/distributions.py,
simulator/normal_day.py, notebooks/data_check.ipynb or scripts/plot_sim.py, docs/figures/*,
tests/unit/test_generator.py):

1. simulator/offline_generator.py --days 14 --seed 42 --start 2026-11-01 --out data/sim
   Produces data/sim/day_01.parquet ... day_14.parquet and meta.json exactly per docs/CONTRACTS.md.
   No services needed — pure generation using data/seed/.
   Realism requirements (put the parameters in simulator/distributions.py as constants):
   - Business days Sun–Thu; Fri/Sat volume ≈ 2% of a business day.
   - Intraday Asia/Amman profile: peak 09:00–12:00, dip 13:00–14:00, decline after 16:00,
     near zero 22:00–07:00. Model as a non-homogeneous Poisson process.
   - Channel mix and log-normal amounts: CliQ 70% (median ~80 JOD, cap 5,000),
     RTGS 20% (median ~15,000, cap 500,000), SWIFT 10% (median ~40,000, cap 2,000,000).
   - 5,000–20,000 payments per business day.
   - Each payment emits its full chain: CREATED, VALIDATED (+1–5 s), APPROVED (+2–40 min,
     checker from the maker's usual checkers 97% of the time, otherwise another checker),
     second APPROVED for amounts > 50,000 JOD by a distinct checker, LIMIT_CHECKED (+1–10 s),
     SIGN_REQUESTED (+5–120 s), SIGNED (+<1 s), SETTLED (+<1 s).
   - 3% of payments go to beneficiaries first seen that day.
   - Month-end payroll: last business day of the month 10:00–11:00, salary_batch via payroll_svc.
   - is_attack = false everywhere.
   Must run in < 5 minutes for 14 days. Use numpy vectorization; write with pyarrow.
2. normal_day.py --rate 10 --duration 600: sends live traffic through the real services
   (payments create -> approve -> check-limits -> submit) using the same distributions, with
   asyncio + httpx and a bounded concurrency; prints a summary every 10 s.
3. A plot script writing docs/figures/hourly_volume.png and amount_by_channel.png.

Tests: determinism (hash of day_01 identical across runs), every chain is valid per order and
maker != checker, dual approval above 50,000, timestamps increasing, channel mix within ±3%.

Verify:
  python simulator/offline_generator.py --days 14 --seed 42 --out data/sim
  pytest tests/unit/test_generator.py
If time is short, deliver days 01–03 first, push, notify AI-2 and AI-3, then complete the rest.
```

## 4. Verification (Run It Yourself)

```bash
python simulator/offline_generator.py --days 14 --seed 42 --out data/sim
  pytest tests/unit/test_generator.py
If time is short, deliver days 01–03 first, push, notify AI-2 and AI-3, then complete the rest.
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- **P2-G** · Train Markov on Real Data (AI-2)
- **P2-H** · Train Isolation Forest & Baselines File (AI-3)
- **P3-E** · Attack Data for Scenarios 6 & 9 (AI-1)

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
