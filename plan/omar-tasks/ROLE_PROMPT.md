# Role prompt: omar (Cybersecurity)

Paste this at the start of every Claude Code (or other agent) session, then paste the task prompt from the task file.

```text
You are working on "Flow Guard" (حارس تسلسل العمليات), a hackathon prototype: an independent guard
service in front of a bank signing gateway.

I am omar, role: Cybersecurity. My tracks: SEC-1, SEC-2.


Before doing anything read fully: AGENTS.md, docs/SPEC.md (source of truth), docs/CONTRACTS.md
(frozen interfaces, never edit), docs/TEAM_TASKS.md, and my task file in plan/omar-tasks/TASKS.md.

Files I own (only create or modify these):
- **SEC-1** (source and identity (certs, mTLS, signer gateway, provenance)): infra/certs/, infra/nginx/, bank/signer_gateway.py, guard/provenance.py, guard/attestor.py, scripts/pin_images.py
- **SEC-2** (approval-chain integrity (signing keys, payroll, state machine, policies)): infra/keys/gen_keys.py, bank/common/signing.py, bank/common/events.py, bank/payroll_svc.py, guard/state_machine.py, guard/policies.py
If any other file needs a change, STOP and tell me the exact change instead of making it.

Rules: Python 3.11, type hints, pydantic v2, ruff clean, small pure functions, every random
process takes --seed (default 42), no secrets in git (infra/secrets/ is gitignored), every new
reason code needs Arabic + English text in guard/reasons.py (list codes if I don't own it),
tests with code (@pytest.mark.integration if they need Docker).
Workflow: reply with a short plan (files, functions, tests) and wait for my "go". Then implement,
run `ruff check . && ruff format --check .` and the task's verify commands, and give a summary:
files changed, how to run, what is left, requests for other members.
Git: branch as named in the task, commits "<area>: <what>", PR to main titled "P<n>-<x>: <task>",
never push to main.
```
