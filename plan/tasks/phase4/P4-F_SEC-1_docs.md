# P4-F · Documentation

| | |
| --- | --- |
| **Responsible Member** | SEC-1 & SEC-2 |
| **Phase** | 4: Full Verification & Numbers (November 23) |
| **Gate** | G4 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `sec1/docs` or `sec2/docs` |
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
git checkout -b sec1/docs
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P4-F: Documentation`. Include the agent summary and any requests for other members in the description.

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

Task (SEC-1 writes docs/ARCHITECTURE.md and the provenance/mTLS parts of docs/DECISIONS.md;
SEC-2 writes the state machine, signing and policy parts of docs/DECISIONS.md and the
"How to change policy" section of README.md):

- docs/ARCHITECTURE.md: Mermaid diagram of services, networks (bank_net, guard_internal), nginx,
  docker-proxy, guard, signer; the red attack path of the rogue container; a sequence diagram of a
  normal payment and of the blocked attack; trust boundaries; what is fail-closed and why.
- docs/DECISIONS.md: one entry per decision (context, decision, alternatives, consequences):
  attestor-based image check instead of self-reported digest; nginx mTLS termination; Redis Streams
  instead of Kafka; model can only HOLD; canonical JSON; per-payment streams.
- README "How to change policy": edit guard/policies.yaml, restart guard, two-person rule,
  examples (raise SWIFT limit, add a sensitive op).
- README "Limitations" from docs/SPEC.md §11.
Keep documentation in clear, concise English.

Verify: render Mermaid locally (mermaid-cli if installed) or check on GitHub preview.
```

## 4. Verification (Run It Yourself)

```bash
render Mermaid locally (mermaid-cli if installed) or check on GitHub preview.
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- No task depends directly on this one. Notify lead SEC-4 upon merge.

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
