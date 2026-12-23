"""Evaluate combined anomaly model on held-out day_14 plus Scenarios 6 & 9. Owner: AI-3 (P3-C)."""

from __future__ import annotations

import argparse
import json
import time
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

from bank.common.contracts import AuthorizeRequest
from guard.anomaly import combined
from guard.anomaly.features import _compute_vector
from guard.anomaly.train import _build_minute_vectors
from guard.anomaly.tz import PRE_SIGN_EVENT_TYPES
from simulator.attacks.scenarios import generate_collusion_chains, generate_smurfing_burst


def evaluate_all(
    data_dir: Path = Path("data/sim"),
    models_dir: Path = Path("guard/anomaly/models"),
    report_path: Path = Path("results/ai_eval.md"),
) -> str:
    combined.load_models(models_dir)
    feat_ctx = combined.get_feature_context()

    # 1. Held-out day_14 normal traffic (pre-signing chains + CREATED 60 s windows)
    raw_df = pd.read_parquet(data_dir / "day_14.parquet")
    pre_df = raw_df[raw_df["type"].isin(PRE_SIGN_EVENT_TYPES)].sort_values(["payment_id", "ts"])
    minute_vecs = _build_minute_vectors(raw_df, feat_ctx) if feat_ctx is not None else {}

    normal_flags: list[bool] = []
    latencies_ms: list[float] = []
    for _pid, grp in pre_df.groupby("payment_id", sort=False):
        events = grp.to_dict(orient="records")
        if not events:
            continue
        ns_events = [SimpleNamespace(**e) for e in events]
        svc = str(events[0]["service_id"])
        ref_ts = pd.to_datetime(events[0]["ts"], utc=True)
        minute_epoch = int(ref_ts.timestamp() // 60) * 60
        vec = minute_vecs.get((svc, minute_epoch))
        req = AuthorizeRequest(
            payment_id=str(events[0]["payment_id"]),
            op_type=str(events[0]["op_type"]),  # type: ignore[arg-type]
            channel=str(events[0]["channel"]),  # type: ignore[arg-type]
            amount_jod=str(events[0]["amount_jod"]),
            service_id=svc,
        )
        t0 = time.perf_counter()
        res = combined.score(req, ns_events, feature_vector=vec)  # type: ignore[arg-type]
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        normal_flags.append(res.is_anomalous)

    hold_rate = float(np.mean(normal_flags)) * 100.0 if normal_flags else 0.0
    p50_ms = float(np.percentile(latencies_ms, 50)) if latencies_ms else 0.0
    p95_ms = float(np.percentile(latencies_ms, 95)) if latencies_ms else 0.0

    # 2. Scenario 9: Collusion chains (valid order, new pair, 02:30 Amman, new beneficiary)
    collusion_chains = generate_collusion_chains(count=50, seed=42)
    collusion_hits = 0
    for ch in collusion_chains:
        ns_events = [SimpleNamespace(**e) for e in ch]
        req = AuthorizeRequest(
            payment_id=ch[0]["payment_id"],
            op_type="outgoing_transfer",
            channel="swift",
            amount_jod=ch[0]["amount_jod"],
            service_id="payments_svc",
        )
        res = combined.score(req, ns_events)  # type: ignore[arg-type]
        if res.is_anomalous:
            collusion_hits += 1
    collusion_rate = (collusion_hits / len(collusion_chains)) * 100.0

    # 3. Scenario 6: Smurfing burst (15 structured payments in one 60 s window)
    smurf_events = generate_smurfing_burst(count=15, seed=42)
    smurf_vec = _compute_vector(
        smurf_events, datetime(2026, 11, 22, 8, 0, 50, tzinfo=UTC), ctx=feat_ctx
    )
    smurf_req = AuthorizeRequest(
        payment_id=smurf_events[-1]["payment_id"],
        op_type="outgoing_transfer",
        channel="swift",
        amount_jod=smurf_events[-1]["amount_jod"],
        service_id="payments_svc",
    )
    smurf_history = [SimpleNamespace(**smurf_events[-1])]
    smurf_res = combined.score(
        smurf_req,
        smurf_history,  # type: ignore[arg-type]
        feature_vector=smurf_vec,
    )

    json_path = report_path.with_suffix(".json")
    metrics = {
        "normal_chains": len(normal_flags),
        "normal_hold_rate_pct": round(hold_rate, 2),
        "latency_p50_ms": round(p50_ms, 2),
        "latency_p95_ms": round(p95_ms, 2),
        "collusion_hits": collusion_hits,
        "collusion_total": len(collusion_chains),
        "collusion_detection_pct": round(collusion_rate, 1),
        "smurfing_score": round(float(smurf_res.score), 4),
        "smurfing_is_anomalous": bool(smurf_res.is_anomalous),
        "smurfing_factors": list(smurf_res.top_factors),
    }

    lines = [
        "# Combined AI Model Evaluation (`day_14` held-out + Scenarios 6 & 9)",
        "",
        f"- **Held-out normal chains (`day_14`):** `{metrics['normal_chains']}`",
        f"- **Normal HOLD rate (`day_14`):** **`{metrics['normal_hold_rate_pct']:.2f}%`**",
        f"- **Latency `p50` / `p95`:** `{metrics['latency_p50_ms']:.2f} ms` / **`{metrics['latency_p95_ms']:.2f} ms`** (budget `< 10 ms`)",
        f"- **Scenario 9 (Collusion detection):** **`{metrics['collusion_detection_pct']:.1f}%`** (`{collusion_hits}/{len(collusion_chains)}`)",
        f"- **Scenario 6 (Smurfing burst score):** **`{metrics['smurfing_score']:.4f}`** (`is_anomalous={metrics['smurfing_is_anomalous']}`, factors: {', '.join(metrics['smurfing_factors']) or 'none'})",
        "",
        "## Guarantees",
        "",
        "- Combined backend uses **no `pandas`** on the hot path.",
        "- AI outputs add `UNUSUAL_SEQUENCE` (→ `HOLD`) only; they **never** issue `BLOCK` or `FREEZE` alone.",
    ]
    text = "\n".join(lines) + "\n"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(text, encoding="utf-8")
    json_path.write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return text


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate combined AI anomaly scorer")
    parser.add_argument("--data", default="data/sim")
    parser.add_argument("--models", default="guard/anomaly/models")
    parser.add_argument("--out", default="results/ai_eval.md")
    args = parser.parse_args()
    text = evaluate_all(Path(args.data), Path(args.models), Path(args.out))
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
