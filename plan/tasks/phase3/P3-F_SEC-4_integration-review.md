# P3-F · Integration Review

| | |
| --- | --- |
| **Responsible Member** | SEC-4 (Thaer) |
| **Phase** | 3: AI Integration (November 22, 14:00 to 23:00) |
| **Gate** | G3 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `sec4/integration` |
| **Depends On** | P3-B, P3-D |

---

## 1. Before You Start

- [ ] **P3-B** · Combine Models, Tune Threshold & Connect to Guard (AI-3) is merged into `main`. File: `phase3/P3-B_AI-3_combined-thresholds.md`
- [ ] **P3-D** · Dynamic Breaker Thresholds & Scenario 7 (SEC-3) is merged into `main`. File: `phase3/P3-D_SEC-3_breaker-dynamic.md`
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b sec4/integration
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P3-F: Integration Review`. Include the agent summary and any requests for other members in the description.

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

Task (SEC-4, review + glue only; files you own: guard/decision.py, guard/api.py, Makefile,
docker-compose.yml):

1. Review the diff of guard/anomaly/ and guard/circuit_breaker.py merged today against
   docs/SPEC.md §5.5, §5.7, §5.8 and docs/CONTRACTS.md. Report deviations as a checklist.
2. Ensure decision.py passes the right `history` to anomaly.score and calls
   features.record_event; ensure the model can only ADD reasons (never BLOCK).
3. Run the whole test suite: make test && make test-int. Fix glue issues in your files; for bugs in
   other owners' files, write precise issue descriptions (file, function, failing test, expected).
4. Confirm gate G3 from docs/BUILD_SEQUENCE.md and write the result to docs/GATES.md
   (date, gate, each criterion PASS/FAIL with the command used).

Verify: make test && make test-int
```

## 4. Verification (Run It Yourself)

```bash
make test && make test-int
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- No task depends directly on this one. Notify lead SEC-4 upon merge.

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
