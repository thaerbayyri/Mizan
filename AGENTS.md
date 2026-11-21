# AGENTS.md: Flow Guard (Mizan)

Shared instructions for **any** AI coding agent (Claude Code, Codex, Gemini CLI, Cursor, Copilot) working in this repo. Follow the structure and rules below exactly so every team member's agent produces compatible work.

## Current state

Phase 0 foundations are on `main`: the full folder tree (every module is a docstring-only stub naming its owner), `pyproject.toml`, `docker-compose.yml` (redis + postgres only), `Makefile`, CI, `guard/policies.yaml` and the frozen `docs/CONTRACTS.md` with its pydantic mirror `bank/common/contracts.py`. Business logic is built phase by phase (P0 → P5) by 5 people covering 7 tracks, each from their own task files. Do not invent code layout beyond what is described here; the spec is the source of truth.

- Full technical spec (English): [`docs/SPEC.md`](docs/SPEC.md) (copy of `plan/tasks/flow-guard-claude-code-prompt.md`; `docs/TEAM_TASKS.md` and `docs/BUILD_SEQUENCE.md` sit beside it). The folder skeleton with docstring-only stubs (each states its owner) exists since P0-A.
- Project plan, scenarios, metrics, demo (Arabic): [`خطة مشروع حارس تسلسل العمليات.md`](plan/خطة مشروع حارس تسلسل العمليات.md)
- Who does what and what each hands over: [`حارس تسلسل العمليات توزيع المهام التفصيلي.md`](plan/tasks/حارس تسلسل العمليات توزيع المهام التفصيلي.md)
- One file per task with a ready prompt: [`plan/tasks/`](plan/tasks/README.md) (index by member and by phase)
- Project overview and team roles: [`README.md`](README.md)
- **Install, Docker usage, ports, troubleshooting: [`docs/SETUP.md`](docs/SETUP.md). Read it before running anything.**

Docs are written in Arabic. Code, identifiers, commit messages and PR titles' technical parts are English.

## What the product is

An independent **guard** service in front of a bank's signing gateway. `POST /authorize` returns `ALLOW | HOLD | BLOCK | FREEZE`. A signing request passes only if all hold:

1. **State machine:** the payment went through `CREATED → VALIDATED → APPROVED → LIMIT_CHECKED → SIGN_REQUESTED` in order, maker ≠ checker, dual approval above a threshold, step timeouts, signed once.
2. **Provenance:** caller has an mTLS identity (CN = service id), its container image digest is in the pinned allowlist, and the op type is allowed for that service.
3. **Circuit breaker:** sliding-window (60 s / 600 s) count and sum per account, channel and global; ladder `NORMAL → HOLD_NEW → CHANNEL_FROZEN → GLOBAL_FROZEN`; reset needs two operators.
4. **Sensitive ops / AI:** sensitive ops always go to human review. Markov + IsolationForest scores can only add reasons (HOLD), never BLOCK alone.

Every decision is written to a hash-chained audit log **before** the response. Guard errors and guard downtime are fail-closed (BLOCK / signer rejects everything).

## Target repository layout

```text
bank/        mock bank, one FastAPI service per file; bank/common/ = events, signing, clients, config
guard/       api, state_machine, provenance, attestor, circuit_breaker, sensitive_ops,
             decision (orchestration), reasons (AR+EN texts), audit_log, policies(.py/.yaml), anomaly/
simulator/   normal_day.py (live), offline_generator.py (training data), attacks/
infra/       nginx (mTLS), certs/, keys/, sql/init.sql, secrets/ (gitignored)
scripts/     pin_images, verify_audit, run_baseline, run_guarded, report
dashboard/   Streamlit app (Arabic, RTL)
tests/       unit/, scenarios/ (12 scenarios, one test each), load/ (Locust)
docs/        SPEC, CONTRACTS, TEAM_TASKS, BUILD_SEQUENCE, DECISIONS, ARCHITECTURE, DEMO
```

Fixed stack: Python 3.11, FastAPI, pydantic v2, Redis 7 Streams/ZSETs, PostgreSQL 16, Ed25519 (`cryptography`), numpy + scikit-learn, Streamlit, pytest (+ fakeredis), Locust, ruff, Docker Compose + Makefile. Record any deviation in `docs/DECISIONS.md`.

## Commands

```bash
make setup        # certs, keys, build, pin images, init DB
make up / down
make train        # offline generator + model training
make test         # unit + scenarios (no Docker needed unless marked integration)
make test-int     # needs compose up
make bench        # Locust, writes p95
make report       # results/metrics.md
make verify-audit
pytest tests/unit/test_x.py::test_name   # single test
ruff check . && ruff format --check .
```

Working now: `setup`, `up`, `down`, `logs`, `test`, `test-int`, `lint`, `fmt`. The other targets print "not implemented yet (owner: X)" and exit 1 until their owner's task lands. Before the first run: `cp .env.example .env` and `pip install -e ".[dev]"`.

## Setup and Docker (summary of docs/SETUP.md)

- Prerequisites: Python 3.11, Docker Desktop running (Compose v2), git. `make` is optional; on Windows use the `docker compose` equivalents.
- First run: `cp .env.example .env` (PowerShell: `Copy-Item .env.example .env`), then `python -m venv .venv`, activate it, `pip install -e ".[dev]"`.
- Tests the way CI runs them: `python -P -m pytest -m "not integration"`. Lint: `python -m ruff check . && python -m ruff format --check .`.
- Stack: `docker compose up -d --build`, status `docker compose --profile attack ps`, stop `docker compose --profile attack --profile sim down`. Attack profile: `docker compose --profile attack up -d --build rogue`.
- Every app container runs `infra/docker/placeholder.py` until its owner replaces their entry's `command:`. Python services listen on 8000 inside the container; healthchecks hit `/health`.
- The guard is on `guard_internal` only and is reached via `guard_nginx`; never attach it to `bank_net`.
- Image deps are pinned in `infra/docker/requirements-*.txt`; when you add a dependency, add it there and to `pyproject.toml`, then verify with `docker compose --profile attack build --no-cache`.
- Never run `docker compose down -v` (wipes the database) unless the user explicitly asks.

## Rules every agent must follow

1. **File ownership.** Only create or modify the files listed under "Files you own" in your task file. If another member's file needs a change, stop and report the exact change instead of making it. Reading any file is fine.
2. **`docs/CONTRACTS.md` is frozen** (event envelope, training data schema, `baselines.json`, anomaly interface, `AuthorizeRequest/Response`, reason codes). Never edit it. Changes need approval from SEC-4 and the affected owner.
3. **Task order.** Do your tasks in the order listed under your member name in `plan/tasks/README.md`; do not start one before its dependencies are merged to `main`.
4. **Plan first.** Reply with a short plan (files, functions, tests) and wait for "go" before writing code.
5. **Code style.** Type hints everywhere, small pure functions for rules (testable without Docker), ruff clean, structured JSON logs with `payment_id` and `trace_id`, every random process takes `--seed` (default 42).
6. **Independence.** The guard may import only the signing/event utilities from `bank/common/`; it must stay droppable in front of any existing gateway. It holds no bank signing keys.
7. **Secrets.** Keys and certs go to `infra/secrets/` (gitignored). Each container mounts only its own key.
8. **Reason codes.** Each new code needs Arabic and English text in `guard/reasons.py`. If you don't own that file, list the codes in your summary.
9. **Tests with code.** Tests must not need Docker unless marked `@pytest.mark.integration`. Money is a 3-decimal string (JOD fils); canonical JSON is `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)`.
10. **Git.** Branch `<member>/<task-slug>` (e.g. `sec4/contracts`), commits `<area>: <what>`, PR to `main` titled `P<n>-<x>: <task>` with the agent summary and any requests to other members. Never push to `main` directly.
11. **Finish with a summary:** files changed, how to run, what is left, requests to other members. The task is done only when its verify commands pass and `ruff check .` is clean.

## Members and tracks

SEC-4 (ثائر, team lead: repo, contracts, bank services, attacks, guard API, integration, red team, demo) · SEC-1 (certs, signer, mTLS/provenance, docs) · SEC-2 (signing keys, payroll, state machine, docs) · SEC-3 (DB schema, audit log, breaker, sensitive ops, Locust) · AI-1 (seed data, offline generator, dashboard, video) · AI-2 (Markov model, clean-machine run) · AI-3 (IsolationForest, thresholds, evaluation, numbers consistency). Details in `README.md` and the distribution doc.

## People

thaer (SEC-4, lead) · omar (SEC-1, SEC-2) · obaida (SEC-3) · jodi (AI-2, AI-3) · tema (AI-1, plus AI help for jodi). Each has `plan/<name>-tasks/` with `ROLE_PROMPT.md` (paste first) and `TASKS.md` (ordered tasks, branches, dependencies). Use your own folder's prompt.
