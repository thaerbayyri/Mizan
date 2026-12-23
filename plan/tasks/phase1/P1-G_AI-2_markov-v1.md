# P1-G · Event Tokens & Markov v1

| | |
| --- | --- |
| **Responsible Member** | AI-2 |
| **Phase** | 1: Mock Bank & Data (November 21, 12:00 to 22:00) |
| **Gate** | G1 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `ai2/markov` |
| **Depends On** | P0-G |

---

## 1. Before You Start

- [ ] **P0-G** · Manual Sample Event Fixtures (AI-2) is merged into `main`. File: `phase0/P0-G_AI-2_sample-fixtures.md`
- [ ] You have read your section in `docs/TEAM_TASKS.md`.
- [ ] `docs/SPEC.md`, `docs/CONTRACTS.md`, and `docs/TEAM_TASKS.md` exist on `main`.

## 2. Implementation Steps

1. Prepare the branch:

```bash
git checkout main && git pull
git checkout -b ai2/markov
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **in full** into the agent. The standard preamble is already included at the top.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P1-G: Event Tokens & Markov v1`. Include the agent summary and any requests for other members in the description.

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

Task (AI-2, files you own: guard/anomaly/tokens.py, guard/anomaly/markov.py,
tests/unit/test_markov.py):

1. tokens.py: tokenize(chain: list[Event], context: TokenContext) -> list[str].
   Each event becomes "<TYPE>|<channel>|h=<work|evening|night>|a=<S|M|L>" and the chain is wrapped
   with "<START>|<service_id>|<op_type>" and "<END>". Extra tokens inserted after APPROVED:
   "pair=<known|new>" (maker/checker pair seen in training) and after CREATED: "ben=<known|new>".
   Hour buckets in Asia/Amman: work 08–16, evening 16–22, night otherwise.
   Amount buckets: S < 1,000; M ≤ 50,000; L > 50,000. TokenContext carries the known pairs and
   known beneficiaries sets (built from training data).
2. markov.py:
   - class MarkovModel: fit(chains_by_service), score_raw(tokens) -> mean negative log prob,
     score(tokens) -> (percentile in [0,1] vs training score distribution, top_factors).
   - First-order transitions per service_id, Laplace smoothing alpha=1 over the vocabulary,
     unseen tokens map to "<UNK>".
   - top_factors: the 2 lowest-probability transitions, translated to human-readable strings via
     a dict in markov.py, e.g. ("APPROVED|...|h=night", "pair=new") -> "Overnight approval by an unfamiliar employee pair".
     Never expose raw tokens to the user.
   - save(path)/load(path) with joblib.
   Train now on tests/fixtures/sample_events.json only.

Tests: collusion samples score higher than all normal samples; scoring is deterministic;
score() < 2 ms per chain; top_factors are readable strings without "|" or "=".

Verify: pytest tests/unit/test_markov.py
```

## 4. Verification (Run It Yourself)

```bash
pytest tests/unit/test_markov.py
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- No task depends directly on this one. Notify lead SEC-4 upon merge.

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
