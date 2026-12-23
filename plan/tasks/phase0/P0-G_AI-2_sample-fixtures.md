# P0-G · Manual Sample Event Fixtures

| | |
| --- | --- |
| **Responsible Member** | AI-2 |
| **Phase** | 0: Shared Foundation (November 21, 08:30 to 12:00) |
| **Gate** | G0 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `ai2/fixtures` |
| **Depends On** | P0-B |

---

## 1. Before You Start

- [ ] **P0-B** · Shared Contracts File (SEC-4 (Thaer)) is merged into `main`. File: `phase0/P0-B_SEC-4_contracts.md`
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b ai2/fixtures
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P0-G: Manual Sample Event Fixtures`. Include the agent summary and any requests for other members in the description.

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

Task (AI-2, files you own: tests/fixtures/sample_events.json, tests/fixtures/make_samples.py,
tests/unit/test_fixtures.py):

Create a small hand-designed dataset so the AI team can write code before the real simulator
data exists. make_samples.py (deterministic, --seed) writes sample_events.json containing ~200
payments as full event chains following docs/CONTRACTS.md (no signatures needed — sig = "unsigned"):
- 170 normal outgoing_transfer payments in business hours, maker != checker, known pairs,
  realistic amounts per channel (CliQ small, RTGS medium, SWIFT large), payments > 50,000 JOD
  have two approvals from distinct checkers.
- 20 salary_batch payments from payroll_svc.
- 10 labelled anomalies in a separate key "anomalies": 5 collusion-style (new maker/checker pair,
  02:30 Amman time, new beneficiaries) and 5 bursts of small payments from many accounts within
  3 minutes.
Each payment has a "label" field: "normal" | "collusion" | "smurfing".

Tests: every normal chain has states in exact order; timestamps increase; contract validation
using bank/common/contracts.py passes.

Verify: python tests/fixtures/make_samples.py && pytest tests/unit/test_fixtures.py
```

## 4. Verification (Run It Yourself)

```bash
python tests/fixtures/make_samples.py && pytest tests/unit/test_fixtures.py
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- **P1-G** · Event Tokens & Markov v1 (AI-2)
- **P1-H** · Features & Isolation Forest v1 (AI-3)

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
