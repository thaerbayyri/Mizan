# P0-B · Shared Contracts File

| | |
| --- | --- |
| **Responsible Member** | SEC-4 (Thaer) |
| **Phase** | 0: Shared Foundation (November 21, 08:30 to 12:00) |
| **Gate** | G0 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `sec4/contracts` |
| **Depends On** | P0-A, plus the 30-minute contracts alignment meeting |

---

## 1. Before You Start

- [ ] **P0-A** · Repo Skeleton (M0) (SEC-4 (Thaer)) is merged into `main`. File: `phase0/P0-A_SEC-4_repo-skeleton.md`
- [ ] Note: P0-A, plus the 30-minute contracts alignment meeting
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b sec4/contracts
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P0-B: Shared Contracts File`. Include the agent summary and any requests for other members in the description.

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

Task: create docs/CONTRACTS.md — the frozen interfaces between the AI team and the security team.

Source: section 1 of docs/TEAM_TASKS.md (event envelope, training data files, baselines.json,
anomaly interface, reason codes). Copy them precisely, and make them more exact where they are
ambiguous:
- Event envelope: list every field with type, allowed values, and an example. State the canonical
  JSON function and that "sig" is excluded when signing. State that ts is UTC ISO-8601 with
  milliseconds and "Z".
- Allowed (event type -> emitting service) table from SPEC §5.10 workflows.
- Training data: parquet schema (column, dtype), file naming, which days are train/validation/test
  (day_01–12 train, day_13 threshold calibration, day_14 held-out test).
- baselines.json: full JSON Schema (draft 2020-12) plus one complete example.
- Anomaly interface: exact Python signature of AnomalyResult and score(), latency budget 10 ms,
  behavior on exception.
- AuthorizeRequest and AuthorizeResponse: pydantic-style field list from SPEC §5.8.
- Reason codes: table code | Arabic | English | which control emits it, from SPEC §5.8.
- A "Change process" section: changes need approval from SEC-4 and the affected owner.

Also create bank/common/contracts.py containing ONLY pydantic models for Event, AuthorizeRequest,
AuthorizeResponse and AnomalyResult that match the document exactly (no signing logic — SEC-2 owns
signing). Add tests/unit/test_contracts.py that validates the examples from the document.

Verify: pytest tests/unit/test_contracts.py
```

## 4. Verification (Run It Yourself)

```bash
pytest tests/unit/test_contracts.py
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- **P0-D** · Signing & Keys (SEC-2)
- **P0-F** · Bank Seed Data (AI-1)
- **P0-G** · Manual Sample Event Fixtures (AI-2)
- **P0-H** · Anomaly Interface & Dummy Implementation (AI-3)

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
