# P0-A · Repo Skeleton (M0)

| | |
| --- | --- |
| **Responsible Member** | SEC-4 (Thaer) |
| **Phase** | 0: Shared Foundation (November 21, 08:30 to 12:00) |
| **Gate** | G0 (details in `docs/BUILD_SEQUENCE.md`) |
| **Branch** | `main` directly, since the repository does not exist yet (the only exception) |
| **Depends On** | None |

---

## 1. Before You Start

- [ ] No dependencies on other tasks. You can start immediately.
- [ ] You have read your section in `docs/TEAM_TASKS.md`.

### Special Instructions for This Task

**Before running:** copy the three files into `docs/`:
- `flow-guard-claude-code-prompt.md` as `docs/SPEC.md`
- `flow-guard-team-tasks.md` as `docs/TEAM_TASKS.md`
- `flow-guard-build-sequence.md` as `docs/BUILD_SEQUENCE.md`

Do not paste the standard preamble here because `docs/CONTRACTS.md` does not exist yet. Paste this prompt alone.

## 2. Implementation Steps

1. Prepare the branch:

```bash
# Create the repository on GitHub, then:
git clone <repo-url> flow-guard && cd flow-guard
mkdir -p docs
# Copy the three files into docs/ as described in "Before You Start"
```

2. Open Claude Code (or any coding agent) at the repository root.
3. Paste the prompt **verbatim** into the agent. This task does not use the standard preamble because `docs/CONTRACTS.md` does not exist yet.
4. **Review the agent's plan** before it writes code. Make sure all files it plans to modify belong to you, then type `go`.
5. When it finishes, run the verification commands in Section 4 **yourself**.
6. Open a Pull Request to `main` titled `P0-A: Repo Skeleton (M0)`. Include the agent summary and any requests for other members in the description.

## 3. Prompt

```text
Read docs/SPEC.md, docs/TEAM_TASKS.md and docs/BUILD_SEQUENCE.md fully.

Task: implement ONLY milestone M0 (skeleton) from docs/SPEC.md. Other team members will build
the components in parallel, so you must NOT implement any business logic.

Create:
1. The full directory tree from SPEC section 3. For every Python module in that tree, create the
   file with a module docstring stating its purpose and owner, e.g.
   """State machine for payment workflows. Owner: SEC-2. See docs/SPEC.md §5.4."""
   and nothing else. Owners are in docs/TEAM_TASKS.md.
2. pyproject.toml: Python 3.11, dependencies from SPEC §2 (fastapi, uvicorn[standard], pydantic>=2,
   httpx, redis, psycopg[binary], cryptography, pyyaml, numpy, pandas, pyarrow, scikit-learn,
   joblib, faker, streamlit; dev: pytest, pytest-asyncio, fakeredis, ruff, locust).
   Configure ruff (line-length 100) and pytest (markers: integration, scenario).
3. .gitignore including infra/secrets/, data/sim/, guard/anomaly/models/*.joblib, results/, .venv.
4. docker-compose.yml with ONLY redis:7 and postgres:16 (healthchecks, named volumes,
   env from .env.example). Leave clearly commented placeholders for the other services.
5. .env.example with POSTGRES_USER/PASSWORD/DB, REDIS_URL, SIGNER_MODE=legacy.
6. Makefile with targets from SPEC §7. Implemented now: setup (creates infra/secrets and calls
   the cert/key scripts if they exist), up, down, logs, test (pytest -m "not integration"),
   test-int, lint, fmt. Other targets print "not implemented yet (owner: X)" and exit 1.
7. tests/conftest.py with a fakeredis fixture and a `policy` fixture loading guard/policies.yaml
   (skip if missing).
8. guard/policies.yaml exactly as in SPEC §5.10.
9. .github/workflows/ci.yml: install, ruff, pytest -m "not integration".
10. README.md: short English intro + quickstart (make setup, make up, make test).

Do not create docs/CONTRACTS.md — that is a separate task.

Verify:
- docker compose up -d && docker compose ps   → redis and postgres healthy
- make lint && make test                       → passes (zero or trivial tests is fine)
Then commit "repo: M0 skeleton".
```

## 4. Verification (Run It Yourself)

```bash
- docker compose up -d && docker compose ps   → redis and postgres healthy
- make lint && make test                       → passes (zero or trivial tests is fine)
Then commit "repo: M0 skeleton".
```

The task is only complete when all commands pass and `ruff check .` is clean.

## 5. When Done

After the PR is merged, notify the owners of these downstream tasks:

- **P0-B** · Shared Contracts File (SEC-4 (Thaer))
- **P0-C** · Local Certificates (SEC-1)
- **P0-E** · Database Schema (SEC-3)

**If blocked for more than an hour:** post in the team group describing the issue, what you tried, and what you need.
