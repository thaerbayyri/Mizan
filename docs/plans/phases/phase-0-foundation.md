# Phase 0 · Shared Foundation (`Phase 0` · Gate `G0`)

> **Goal:** Close the shared foundation (policies, certs, signing keys, DB schema, seed data, manual event fixtures, and anomaly interface) so all Phase 1 agents can run in parallel without blockers.
> **Reference:** [`docs/BUILD_SEQUENCE.md`](../../BUILD_SEQUENCE.md) · **Log:** [`docs/GATES.md`](../../GATES.md) · **Guide:** [`AI_AGENT_INSTRUCTOR.md`](../AI_AGENT_INSTRUCTOR.md)
> **Current status:** `IN_PROGRESS` (`P0-A` and `P0-B` done on `main` @ `09fd427`)

---

## 1. Prerequisites Before Launch

- [x] `P0-A` · Repository skeleton and Docker placeholders on `main`.
- [x] `P0-B` · `docs/CONTRACTS.md` and `bank/common/contracts.py` on `main`.
- [ ] Docker Desktop running + `.env` copied from `.env.example` + `.venv` installed (`pip install -e ".[dev]"`).
- [ ] **Quick decision from `thaer` before Wave 1:** Approve or defer adding the 4 extra reason codes (`UNAUTHORIZED_EMITTER`, `DUAL_APPROVAL_MISSING`, `CHAIN_MISMATCH`, `OP_NOT_ALLOWED`) when reaching `P2-E`.

---

## 2. Agent Spawn Waves

```mermaid
flowchart LR
    Pre["Pre-wave: SEC-4 (guard/policies.yaml)"] --> W1
    subgraph W1["Wave 1 — 6 parallel agents (zero file overlap!)"]
        C["P0-C · SEC-1 (certs)"]
        D["P0-D · SEC-2 (signing & keys)"]
        E["P0-E · SEC-3 (db schema)"]
        F["P0-F · AI-1 (seed data)"]
        G["P0-G · AI-2 (sample fixtures)"]
        H["P0-H · AI-3 (anomaly interface)"]
    end
    W1 --> Gate["Gate G0 (docs/GATES.md)"]
```

### Pre-wave (Quick — 5 minutes)
- **`SEC-4`:** Create the missing `guard/policies.yaml` verbatim from [`docs/SPEC.md`](../../SPEC.md) §5.10 (note: `AGENTS.md` assumed it existed, but it is not currently on disk).
  - Verify: `python -P -m pytest tests/unit/test_contracts.py` and confirm the `policy` fixture in `tests/conftest.py` no longer skips the test.

### Wave 1 (Fully parallel — run 2 to 6 agents together with `git worktree`)
There are zero shared files among these 6 tasks, so they can be merged in any order.

| Task | Title | Role | Branch | Depends On | Prompt File | Status |
| --- | --- | --- | --- | --- | --- | --- |
| `P0-A` | Repo skeleton (M0) | [`SEC-4`](../roles/role-sec4-lead-integration.md) | `main` | None | [`P0-A`](../../../plan/tasks/phase0/P0-A_SEC-4_repo-skeleton.md) | ✅ Done |
| `P0-B` | Shared contracts | [`SEC-4`](../roles/role-sec4-lead-integration.md) | `sec4/contracts` | `P0-A` | [`P0-B`](../../../plan/tasks/phase0/P0-B_SEC-4_contracts.md) | ✅ Done |
| `P0-C` | Local certs (`gen_certs.sh`) | [`SEC-1`](../roles/role-sec1-provenance.md) | `sec1/certs` | `P0-A` | [`P0-C`](../../../plan/tasks/phase0/P0-C_SEC-1_certs.md) | ⏳ Ready |
| `P0-D` | Signing & keys (Ed25519) | [`SEC-2`](../roles/role-sec2-state-machine.md) | `sec2/signing` | `P0-B` | [`P0-D`](../../../plan/tasks/phase0/P0-D_SEC-2_signing-keys.md) | ⏳ Ready |
| `P0-E` | Database schema (`init.sql`, `roles.sql`) | [`SEC-3`](../roles/role-sec3-containment.md) | `sec3/schema` | `P0-A` | [`P0-E`](../../../plan/tasks/phase0/P0-E_SEC-3_db-schema.md) | ⏳ Ready |
| `P0-F` | Bank seed data (`seed_data.py`) | [`AI-1`](../roles/role-ai1-data-dashboard.md) | `ai1/seed` | `P0-B` | [`P0-F`](../../../plan/tasks/phase0/P0-F_AI-1_seed-data.md) | ⏳ Ready |
| `P0-G` | Manual event sample | [`AI-2`](../roles/role-ai2-markov.md) | `ai2/fixtures` | `P0-B` | [`P0-G`](../../../plan/tasks/phase0/P0-G_AI-2_sample-fixtures.md) | ⏳ Ready |
| `P0-H` | Anomaly interface & `stub.py` | [`AI-3`](../roles/role-ai3-iforest-eval.md) | `ai3/interface` | `P0-B` | [`P0-H`](../../../plan/tasks/phase0/P0-H_AI-3_anomaly-interface.md) | ⏳ Ready |

---

## 3. Shared Files & Risks in Phase 0

- **`infra/secrets/`** (gitignored): `P0-C` writes certs and `P0-D` writes private keys; `infra/keys/registry.json` holds public keys only.
- **Windows note:** `infra/certs/gen_certs.sh` requires `bash` (Git Bash or WSL) and `openssl`.
- **Postgres note:** After merging `P0-E` (`infra/sql/init.sql`), applying the schema to an old volume requires re-initialization **with `thaer`'s explicit approval only** (`docker compose down -v` then `up`).
- **Critical path priority:** Start **`P0-F`**, **`P0-D`**, and **`P0-E`** first if running agents sequentially.

---

## 4. Recommended Merge Order

1. Pre-wave: `guard/policies.yaml` (`SEC-4`).
2. `P0-D` (`SEC-2`) + `P0-E` (`SEC-3`) + `P0-F` (`AI-1`) (unblocks all of Phase 1).
3. `P0-C` (`SEC-1`) + `P0-G` (`AI-2`) + `P0-H` (`AI-3`).

---

## 5. Verification Commands & Gate `G0` Closure

```powershell
# PowerShell (from repo root)
Test-Path guard/policies.yaml
bash infra/certs/gen_certs.sh
python infra/keys/gen_keys.py
python -m ruff check .
python -m ruff format --check .
python -P -m pytest -m "not integration"
python -P -m pytest -m integration tests/integration/test_schema.py
```

**`G0` exit criteria (record in [`docs/GATES.md`](../../GATES.md)):**
- [ ] `guard/policies.yaml` exists and matches `SPEC.md` §5.10.
- [ ] All unit tests for `P0-C`…`P0-H` pass with clean `ruff`.
- [ ] `infra/keys/registry.json` and certs in `infra/secrets/certs/` are generated without committing any secret (`git status` does not show `infra/secrets/`).
- [ ] `test_schema.py` passes against Postgres.
