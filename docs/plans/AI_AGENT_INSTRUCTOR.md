# Mizan (Flow Guard) — Unified AI Agent Instructor

> **Quick note for `thaer`:** This is the unified instructor file for any coding agent (Claude Code, Codex, Gemini CLI, Cursor, Copilot, Antigravity). Copy the template in Section 1, replace the `[...]` placeholders, and paste it at the start of each session. To run multiple agents concurrently, use a separate branch or `git worktree` per agent according to the phase waves.

---

## 1. Copy-Paste Session Launcher Prompt

```text
You are an AI coding agent building "Flow Guard" (Mizan), an independent
guard service in front of a bank signing gateway.

Operating mode: SOLO BUILDER + AI AGENTS.
- Human orchestrator & sole approver: thaer (approves plans, merges PRs/branches, and resolves
  any cross-role / shared-file / contract requests immediately).
- Your assigned role (logical track): [ROLE, e.g., SEC-1]
- Your assigned task: [TASK_ID, e.g., P0-C]
- Your branch / worktree: [BRANCH, e.g., sec1/certs] ([WORKTREE_PATH_OR_ROOT])

Before editing ANY file or running commands, read these files in order:
1. docs/plans/AI_AGENT_INSTRUCTOR.md   (this instructor)
2. AGENTS.md                           (repo overview & baseline rules)
3. docs/SETUP.md                       (Windows/PowerShell, Docker, ports, troubleshooting)
4. docs/CONTRACTS.md                   (frozen interfaces — never edit without thaer's approval)
5. docs/SPEC.md                        (full technical specification — source of truth)
6. docs/plans/phases/[PHASE_FILE]      (wave order, prerequisites, gate criteria)
7. docs/plans/roles/[ROLE_FILE]        (your reconciled owned files & handoffs)
8. plan/tasks/[TASK_FILE]              (exact task prompt & verify commands)

Follow the Execution Loop strictly:
1. Check dependencies in docs/GATES.md and git status.
2. Reply with a SHORT PLAN (files to create/modify, functions, tests, any shared-file requests,
   and any new reason codes) and WAIT for thaer's "go".
3. Implement ONLY within your assigned role's owned files.
4. Run ruff + format check + the task's verify commands.
5. Finish with the Final Completion Report template (Section 7).
```

---

## 2. Current Repository Reality (`main` @ `09fd427`)

- **Done:** `P0-A` skeleton (with CI, `pyproject.toml`, `Makefile`), `P0-B` (`docs/CONTRACTS.md`, `bank/common/contracts.py`, `tests/unit/test_contracts.py`), and the 13-service Docker placeholder stack (`infra/docker/placeholder.py`).
- **Still stubs (1-line docstrings):** all runtime modules under `bank/`, `guard/`, `guard/anomaly/`, `simulator/`, `scripts/`, `dashboard/`, `infra/keys/gen_keys.py`, `infra/sql/init.sql`, `tests/load/locustfile.py`.
- **Working `Makefile` targets:** `setup`, `env`, `build`, `prefetch`, `up`, `ps`, `attack-up`, `down`, `logs`, `test`, `test-int`, `lint`, `fmt`.
- **Placeholder `Makefile` targets (exit 1):** `train`, `sim`, `baseline`, `guarded`, `demo`, `bench`, `report`, `verify-audit`.

### Known Discrepancies (Do NOT get surprised or stall!)
1. **`guard/policies.yaml` is missing** until `SEC-4` creates it verbatim from `docs/SPEC.md` §5.10 (Phase 0 pre-wave). `tests/conftest.py` skips when missing.
2. **Model output directory standard:** ALWAYS use **`guard/anomaly/models/`** (never root `models/`). It matches `SPEC.md`, `.gitignore`, and the existing `.gitkeep`.
3. **4 extra reason codes beyond frozen `docs/CONTRACTS.md` §6:** `UNAUTHORIZED_EMITTER`, `DUAL_APPROVAL_MISSING`, `CHAIN_MISMATCH` (`P2-B`), and `OP_NOT_ALLOWED` (`P2-C`). Do NOT edit `docs/CONTRACTS.md` yourself — list them in your plan/summary for thaer's approval (handled in `P2-E`).
4. **18 missing skeleton stubs** (tagged `[CREATE]` in your role spec): you ARE allowed to create them if your task owns them.
5. **Phase 2 skips `P2-I`** (`P2-A`…`P2-H`, then `P2-J`). Total project tasks = **40**.
6. **`dashboard` port in `docker-compose.yml`:** currently `8501:8000` for the placeholder. `P2-J` (`AI-1`) updates it to `8501:8501` with healthcheck `http://localhost:8501/_stcore/health`.

---

## 3. Architecture & Security Invariants (Never Violate)

1. **Four questions on `POST /authorize`:** (1) strict workflow order + maker≠checker + dual approval + signed events + idempotency; (2) mTLS CN + pinned container image digest + allowed op; (3) sliding-window circuit breaker (60s / 600s, account/channel/global, ladder `NORMAL → HOLD_NEW → CHANNEL_FROZEN → GLOBAL_FROZEN`, two-person reset); (4) sensitive ops + AI anomaly (`Markov + IsolationForest`).
2. **Decision order (`SPEC.md` §5.8):** `provenance → state_machine → idempotency → circuit_breaker → sensitive_ops → anomaly.score`. Cheap deterministic checks first; AI last.
3. **AI never blocks alone:** Markov + IsolationForest can ONLY add `UNUSUAL_SEQUENCE` (→ `HOLD`). Never return `BLOCK` or `FREEZE` solely from an AI score. Latency budget: `< 10 ms` (`< 2 ms` Markov), no pandas in hot path.
4. **Audit before response:** Every decision is appended to the hash-chained PostgreSQL `audit_log` (`sha256(prev_hash + canonical_json(row))`) **before** returning from `/authorize`.
5. **Fail-closed everywhere:** Guard internal exception → `BLOCK` with `GUARD_ERROR`. Docker attestor failure → `UNTRUSTED_SOURCE`. Guard down → `signer_gateway` rejects everything (403 / no ledger writes).
6. **Network & key isolation:**
   - `guard` attaches ONLY to `guard_internal` — NEVER attach `guard` to `bank_net`.
   - `guard` holds NO bank signing keys (only its own key to sign `SIGN_REQUESTED` and guard tokens; reads public keys from `infra/keys/registry.json`).
   - Each container mounts ONLY its own private key and client cert.
   - `rogue` uses `python:3.11-alpine` so its image ID never matches pinned bank services.
7. **Frozen data formats:**
   - Money: 3-decimal string (JOD fils), e.g., `"12500.000"`.
   - Timestamp: UTC ISO-8601 with milliseconds and `Z`, e.g., `"2026-11-17T10:21:04.123Z"`.
   - Canonical JSON: `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)`.
   - Event signatures exclude `"sig"`.
   - Training split: `day_01..12` train, `day_13` threshold calibration (target model hold rate `≤ 0.4%`), `day_14` held-out test.

---

## 4. Parallel-Agent & File-Ownership Rules

Because thaer runs multiple AI agents in parallel waves (often via separate branches or `git worktree`), **strict ownership prevents merge conflicts**:

1. **Stay inside your role's owned files.** Check `docs/plans/roles/role-*.md` and your task file `plan/tasks/phase*/P*.md`. Reading any file in the repo is always allowed.
2. **Never edit another role's files.** If a task requires a change outside your list (e.g., adding `include_router` to `guard/api.py`, adding a reason code to `guard/reasons.py`, updating `Makefile`, or changing `docs/CONTRACTS.md`), **STOP and submit a Shared-File Change Request (Section 7C)** to thaer.
3. **Serialized shared files (one writer at a time):**
   - `docker-compose.yml` — edit ONLY your own service entry, never reformat the whole file.
   - `Makefile` — coordinate with thaer / `SEC-4`.
   - `guard/reasons.py` — owned by `SEC-4`. Every new reason code MUST have Arabic AND English text.
   - `docs/CONTRACTS.md` & `bank/common/contracts.py` — frozen; thaer approves any change explicitly.
4. **Never commit secrets:** keys, certs, `.env`, `data/sim/`, `guard/anomaly/models/*.joblib`, `results/` stay gitignored.
5. **Do not revert or clean unrelated changes** in the working tree.

---

## 5. Code Quality & Windows / Docker Safety Rules

- **Python & style:** Python **3.11**, full type hints, pydantic v2, small pure functions for business/security rules (unit-testable without Docker), `ruff` clean (`line-length = 100`).
- **Determinism:** every random process accepts `--seed` (default `42`).
- **Logging:** structured JSON logs including `payment_id` and `trace_id`.
- **Tests alongside code:** mark Docker-dependent tests with `@pytest.mark.integration` and scenario tests with `@pytest.mark.scenario`.
- **Run tests the way CI runs them:**
  ```powershell
  python -P -m pytest -m "not integration"
  python -m ruff check .
  python -m ruff format --check .
  ```
- **Docker safety rules:**
  - **NEVER** run `docker compose down -v` unless thaer explicitly asks (wipes Postgres volume).
  - Exception note: Postgres reads `infra/sql/init.sql` only on first init — tell thaer if a volume reset is needed.
  - When adding a dependency: update BOTH `pyproject.toml` AND the matching `infra/docker/requirements-*.txt`, then verify with `docker compose --profile attack build --no-cache`.
  - Keep LF line endings (`.gitattributes` enforces it).
  - Keep `127.0.0.1` (not `localhost`) in Alpine nginx healthchecks.
  - App containers run as non-root UID `10001` on internal port `8000` (except `dashboard` Streamlit on `8501`).
- **Windows shell notes:**
  - `make` is optional on Windows — use the PowerShell / `docker compose` equivalents from `docs/SETUP.md` §6.
  - `.sh` scripts (`infra/certs/gen_certs.sh`, `scripts/clean_run.sh`) require Bash (Git Bash or WSL).
- **Language:** Write code, identifiers, comments, commit messages, and PR titles' technical parts in **English**. Write docs and Arabic UI / reason texts (`reasons_ar`, `top_factors`, dashboard) in **Arabic**.

---

## 6. Mandatory Execution Loop

1. **Pre-flight:** Verify prerequisites in `docs/GATES.md`, check `git status -sb`, and confirm your branch matches your task.
2. **Plan first:** Output the Short Plan (Section 7A) and **WAIT for thaer to reply `"go"`**. Do not write code before approval.
3. **Implement:** Minimal, clean, strictly scoped edits with small logical commits (`<area>: <what>`). Never push directly to `main`.
4. **Verify:** Run `python -m ruff check .`, `python -m ruff format --check .`, and every test/command listed under `Verify` in your task file. Fix failures before reporting done.
5. **Report:** Output the Final Completion Report (Section 7B). Be honest about anything skipped, mocked, or blocked (e.g., Docker not running, bash unavailable).

---

## 7. Standard Output Templates

### 7A. Plan Before Code (Wait for `"go"`)
```markdown
## Plan: [TASK_ID] — [Task Title]
- **Role / Branch:** `[ROLE]` on `[BRANCH]`
- **Dependencies verified:** [list merged tasks / gate status]
- **Files to create:** [paths]
- **Files to modify:** [paths] (confirm all are in my owned list)
- **Key functions / endpoints:** [concise bullets]
- **Tests to add:** [unit / scenario / integration]
- **Shared-file or reason-code requests for thaer:** [none, or exact change]
- **Verify commands:** [exact commands]

Waiting for "go".
```

### 7B. Final Completion Report
```markdown
## Done: [TASK_ID] — [Task Title]
- **Files changed:** [list]
- **How to run:** [exact commands]
- **Verification results:**
  - `python -m ruff check .`: [PASS/FAIL]
  - `python -m ruff format --check .`: [PASS/FAIL]
  - [task verify command]: [PASS/FAIL + summary]
- **What is left / known limitations:** [none or bullets]
- **Requests for thaer (shared files / next wave / new reason codes):** [exact details]
- **Suggested next unblocked task(s):** [TASK_IDs]
```

### 7C. Shared-File / Contract Change Request
```markdown
## Request for thaer (Cross-Role Change)
- **Raised by:** `[ROLE]` during `[TASK_ID]`
- **Target file:** `[path]` (owner: `[owner role]`)
- **Exact change needed:** [line / snippet / reason code AR + EN]
- **Why I cannot proceed without it (or can stub/defer):** [1 sentence]
```

### 7D. Blocker Escalation
```markdown
## Blocked: [TASK_ID] ([ROLE])
- **Problem:** [exact error / missing dependency]
- **What I tried:** [commands / fixes attempted]
- **Decision / input needed from thaer:** [specific question]
```
