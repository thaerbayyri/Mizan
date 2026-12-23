# P4-B · Red Team Attempts Against Guard

| | |
| --- | --- |
| **Responsible Member** | SEC-4 (Thaer) |
| **Phase** | 4: Full Verification & Numbers (November 23) |
| **Gate** | G4 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `sec4/red-team` |
| **Depends On** | G3 |

---

## 1. Before You Start

- [ ] **Gate G3** verified and recorded in `docs/GATES.md`. Requirements are in `docs/BUILD_SEQUENCE.md`.
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b sec4/red-team
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P4-B: Red Team Attempts Against Guard`. Include the agent summary and any requests for other members in the description.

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

Task (SEC-4, files you own: tests/redteam/*.py, docs/RED_TEAM.md):

Write one automated test per attack attempt against the running stack, then document results in
docs/RED_TEAM.md (attempt | expected | result | fix/owner):
1. Call guard:8000 directly from bank_net bypassing nginx with a forged X-Client-CN header
   (must be unreachable — network isolation).
2. Send X-Client-CN through nginx without a client cert (nginx must reject) and with a cert from
   a different self-made CA.
3. Replay a captured guard->signer token; use an expired token; modify amount after signing.
4. Event signed by limits_svc claiming type APPROVED; event with valid signature but altered
   payment_id.
5. Split a 600,000 JOD transfer into 600 × 1,000 JOD with valid approvals.
6. Hammer /authorize while restarting the guard container: no ALLOW may be issued without an
   audit row; signer must reject during downtime.
7. Try to edit guard/policies.yaml inside the running container (read-only filesystem expected).
For any successful bypass, open an issue for the owner with reproduction steps.

Verify: pytest tests/redteam -m integration
```

## 4. Verification (Run It Yourself)

```bash
pytest tests/redteam -m integration
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- No task depends directly on this one. Notify lead SEC-4 upon merge.

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
