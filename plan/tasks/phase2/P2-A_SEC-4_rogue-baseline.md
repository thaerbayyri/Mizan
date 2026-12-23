# P2-A · Rogue Container & Attack Baseline

| | |
| --- | --- |
| **Responsible Member** | SEC-4 (Thaer) |
| **Phase** | 2: Attack & Deterministic Guard (November 21 night to November 22 14:00) |
| **Gate** | G2 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `sec4/attack` |
| **Depends On** | G1 |

---

## 1. Before You Start

- [ ] **Gate G1** verified and recorded in `docs/GATES.md`. Requirements are in `docs/BUILD_SEQUENCE.md`.
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b sec4/attack
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P2-A: Rogue Container & Attack Baseline`. Include the agent summary and any requests for other members in the description.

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

Task (SEC-4, files you own: simulator/attacks/rogue/Dockerfile, simulator/attacks/rogue/attacker.py,
simulator/attacks/binance_replay.py, scripts/run_baseline.py, docker-compose.yml profile "attack",
tests/integration/test_baseline_attack.py):

Reproduce the Binance pattern from docs/SPEC.md §5.12:
1. rogue image: a DIFFERENT Dockerfile (e.g. python:3.11-alpine base, extra package) so its image
   id differs from payments_svc. It mounts infra/secrets/certs/stolen/ and infra/secrets/keys/stolen/
   (copies of payments_svc credentials). attacker.py signs its requests and events with the stolen
   key and presents the stolen cert.
2. binance_replay.py --duration 120 --rate 50 --channels swift,rtgs,cliq --seed 42 --target auto:
   concurrent sign requests to attacker beneficiaries (is_attacker=true) from many accounts,
   amounts shaped like real traffic but skewed large on SWIFT/RTGS, NO approval chain
   (it may emit a fake CREATED to look plausible). target=auto -> signer directly when
   SIGNER_MODE=legacy, guard /authorize when guarded. Records every request with timestamp
   and response to results/attack_<mode>.jsonl.
3. scripts/run_baseline.py: ensures SIGNER_MODE=legacy, runs normal_day.py in the background at
   rate 5, starts the rogue container, runs the replay, then reads signer /stats and writes
   results/baseline.json {loss_jod, attack_requests, successful, duration_s, started_at, ended_at}.
4. compose: rogue service under profile "attack" on bank_net.

Integration test: in legacy mode the replay for 10 s yields loss_jod > 0 and successful > 0.

Verify: make baseline   → results/baseline.json shows a large loss
```

## 4. Verification (Run It Yourself)

```bash
make baseline   → results/baseline.json shows a large loss
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- No task depends directly on this one. Notify lead SEC-4 upon merge.

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
