# P2-B · Policies, State Machine & Deduplication

| | |
| --- | --- |
| **Responsible Member** | SEC-2 |
| **Phase** | 2: Attack & Deterministic Guard (November 21 night to November 22 14:00) |
| **Gate** | G2 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `sec2/state-machine` |
| **Depends On** | P0-D (can start during Phase 1) |

---

## 1. Before You Start

- [ ] **P0-D** · Signing & Keys (SEC-2) is merged into `main`. File: `phase0/P0-D_SEC-2_signing-keys.md`
- [ ] Note: P0-D (can start during Phase 1)
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b sec2/state-machine
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P2-B: Policies, State Machine & Deduplication`. Include the agent summary and any requests for other members in the description.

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

Task (SEC-2, files you own: guard/policies.py, guard/state_machine.py, guard/idempotency.py,
tests/unit/test_policies.py, tests/unit/test_state_machine.py, tests/scenarios/test_02_*.py ..
test_05_*.py):

1. guard/policies.py: pydantic v2 models for guard/policies.yaml (SPEC §5.10) with validation:
   states unique and ordered, every emitter is a known service, numeric limits > 0, business hours
   parse. load_policy(path) raises PolicyError on any problem (the guard must refuse to start).
2. guard/state_machine.py: evaluate(events, request, policy, registry, now) -> Result(ok, reasons)
   as a pure function implementing every rule in docs/SPEC.md §5.4 and docs/TEAM_TASKS.md SEC-2:
   BAD_EVENT_SIGNATURE, UNAUTHORIZED_EMITTER, INCOMPLETE_CHAIN (missing, skipped, reordered,
   duplicated states, or extra states after LIMIT_CHECKED), MAKER_IS_CHECKER,
   DUAL_APPROVAL_MISSING, STEP_TIMEOUT (per-step and limit-to-sign), CHAIN_MISMATCH (amount,
   channel, beneficiary, account, op_type across all events and vs the request).
   Collect ALL failing reasons, not only the first. Must run < 5 ms for 7 events.
3. guard/idempotency.py: claim(payment_id, redis) -> bool using SET NX EX 86400.
4. Unit tests: at least one pass and one fail case per rule; property-style test that any
   permutation of a valid chain other than the correct order fails.
5. Scenario tests (marker scenario) calling state_machine directly with signed events:
   02 no approval -> fail INCOMPLETE_CHAIN; 03 maker approves own -> MAKER_IS_CHECKER;
   04 APPROVED signed with limits_svc key or tampered -> BAD_EVENT_SIGNATURE / UNAUTHORIZED_EMITTER;
   05 claim twice -> second False.
List any new reason codes for guard/reasons.py in your summary.

Verify: pytest tests/unit/test_policies.py tests/unit/test_state_machine.py -m "not integration"
        pytest -m scenario -k "02 or 03 or 04 or 05"
```

## 4. Verification (Run It Yourself)

```bash
pytest tests/unit/test_policies.py tests/unit/test_state_machine.py -m "not integration"
        pytest -m scenario -k "02 or 03 or 04 or 05"
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- **P2-E** · Guard API & Decision Logic (SEC-4 (Thaer))

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
