# Live Demo Script — Flow Guard (`docs/DEMO.md`)

- **Total Duration:** **3 minutes** (runs fully locally, offline)
- **Run Command:** `python scripts/demo.py` or `make demo`
- **Backup Video:** `docs/demo.mp4` (see [`scripts/record_demo.md`](../scripts/record_demo.md))

---

## 1. Timing Table and Script

| Time | Step | Speaker Action (`thaer`) | What to Say (Brief Script) | Shown on Screen |
| --- | --- | --- | --- | --- |
| `0:00 – 0:25` | 1. Opening | Opens `http://localhost:8501` (Bank Managers Center) and `http://localhost:8502` (Attacker Console) | "Inspired by the Binance heist: the attacker didn't steal the keys, they got the signing system to sign requests that bypassed approvals. Mizan is an independent guard in front of the signing gateway." | Dual dashboards · 4 KPI cards (`last 100`) & rogue health badge |
| `0:25 – 1:15` | 2. Without Guard (`Legacy`) | Presses `Enter` in terminal (`run_baseline.py`) or fires `signer` Legacy target from `:8502` | "In legacy mode, unauthorized requests are accepted immediately with no approval-chain verification — `46/50` signed for `3,031,756.186 JOD` in losses." | Red `Legacy / Unguarded` banner · rising loss counter |
| `1:15 – 2:10` | 3. With Guard (`Guarded`) | Presses `Enter` (`run_guarded.py`) or clicks presets on `:8502` (`No-Approval ×5`, `Smurfing ×10`, `SWIFT 150k`) | "We replay the exact same attack through the guard: mTLS + container image attestation + state machine + circuit breaker + HOLD-only AI. Result: `50/50 BLOCK` in `0.57 seconds` and `0.000 JOD` lost (`0.00%` loss ratio)." | Protected `3,530,494.679 JOD` · `BLOCK` (`UNTRUSTED_SOURCE`) |
| `2:10 – 2:45` | 4. Audit & Numbers | Presses `Enter` (`verify_audit.py` + `results/metrics.md`) and opens Audit Log tab on `:8501` | "Every decision is written to a hash-chained audit log before returning a response. We passed all 12 scenarios (`13/13`), `7/7` Red Team tests, and all 4 quantitative targets." | `head_hash` + 12-scenario table + 4 green metrics |
| `2:45 – 3:00` | 5. Closing | — | "Mizan doesn't prevent the initial breach — it turns a multi-million-dollar catastrophe into a contained incident stopped in fractions of a second." | Ready for judge Q&A |

---

## 2. Recovery Plan (If Something Fails During the Demo)

1. If any Docker call stalls or a container disconnects: press `Ctrl-C` to stop `scripts/demo.py` cleanly.
2. Switch immediately to the backup video `docs/demo.mp4` (same 4 steps in identical order).
3. Show the pre-saved results: [`results/metrics.md`](../results/metrics.md), [`docs/RED_TEAM.md`](RED_TEAM.md), and [`docs/ARCHITECTURE.md`](ARCHITECTURE.md).

---

## 3. Expected Judge Questions and Answers

1. **Does the guard prevent the initial server compromise?**
   - No. It assumes a service may be compromised or its certificate stolen, and prevents that from turning into unauthorized withdrawals by verifying the container image digest (`docker-proxy`) and Ed25519-signed approval sequence.
2. **What if the guard itself goes down?**
   - The system is fully `fail-closed`: `signer_gateway` (`SIGNER_MODE=guarded`) rejects any request (`HTTP 403`) that lacks a valid, short-lived `X-Guard-Token` (`<= 30s`).
3. **Can the AI model block legitimate transactions?**
   - No. The combined model (Markov + IsolationForest) is strictly **`HOLD-only`** (`UNUSUAL_SEQUENCE`) for human review and can never issue `BLOCK` or `FREEZE` alone.
4. **What about collusion between maker and checker?**
   - Collusion passes deterministic state-machine checks, so the Markov model (`100.0%` detection on 50 simulated cases in Scenario 9) flags unusual actor pairs and hours for human review, backed by the dynamic circuit breaker.
5. **Is the data real?**
   - No. All transactions are deterministic synthetic simulations (`seed=42`), disclosed transparently in `results/metrics.md`.
6. **How did you meet all four quantitative targets?**
   - **Loss ratio:** `0.00%` (`0.000 JOD` loss vs `3,031,756.186 JOD` unguarded legacy baseline; `3,530,494.679 JOD` protected).
   - **Detection time:** `0.57 s` (`0.5720 s` first attack → first `BLOCK`, vs `< 5 s` target).
   - **Normal HOLD rate (`day_14`):** `0.25%` across `7,747` chains (`< 0.5%` target), with `100.0%` collusion detection (`50/50`) and `0.9998` Scenario 6 smurfing score.
   - **`/authorize` `p95` latency:** `37.00 ms` at `332.05 req/s` with `0` errors across `4,805` requests (`< 50 ms` target, backed by nginx upstream `keepalive 32` + TLS session caching and 2 `uvicorn` workers).
