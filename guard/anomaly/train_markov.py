"""Train MarkovModel on simulated days 1–12 and evaluate on day 13. Owner: AI-2 (P2-G)."""

from __future__ import annotations

import argparse
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import joblib
import numpy as np
import pandas as pd

from guard.anomaly.manifest import update_manifest
from guard.anomaly.markov import MarkovModel
from guard.anomaly.tokens import TokenContext, tokenize
from guard.anomaly.tz import PRE_SIGN_EVENT_TYPES


def _parse_day_range(spec: str) -> list[int]:
    if "-" in spec:
        start_s, end_s = spec.split("-", 1)
        return list(range(int(start_s), int(end_s) + 1))
    return [int(x.strip()) for x in spec.split(",") if x.strip()]


def _load_days(data_dir: Path, days: list[int]) -> pd.DataFrame:
    frames = [pd.read_parquet(data_dir / f"day_{d:02d}.parquet") for d in days]
    return pd.concat(frames, ignore_index=True)


def _extract_chains(df: pd.DataFrame) -> list[tuple[str, list[dict[str, Any]]]]:
    chains: list[tuple[str, list[dict[str, Any]]]] = []
    pre_df = df[df["type"].isin(PRE_SIGN_EVENT_TYPES)].sort_values(["payment_id", "ts"])
    for _pid, grp in pre_df.groupby("payment_id", sort=False):
        events = grp.to_dict(orient="records")
        if not events:
            continue
        service_id = str(events[0]["service_id"])
        chains.append((service_id, events))
    return chains


def _build_context(chains: list[tuple[str, list[dict[str, Any]]]]) -> TokenContext:
    known_pairs: set[tuple[str, str]] = set()
    known_beneficiaries: set[str] = set()
    for _svc, events in chains:
        makers = {str(e["actor_id"]) for e in events if e.get("type") == "CREATED"}
        checkers = {str(e["actor_id"]) for e in events if e.get("type") == "APPROVED"}
        for m in makers:
            for c in checkers:
                known_pairs.add((m, c))
        for e in events:
            known_beneficiaries.add(str(e["beneficiary_id"]))
    return TokenContext(known_pairs=known_pairs, known_beneficiaries=known_beneficiaries)


def _make_collusion_chains(
    count: int = 50, seed: int = 42
) -> list[tuple[str, list[dict[str, Any]]]]:
    rng = np.random.default_rng(seed)
    chains: list[tuple[str, list[dict[str, Any]]]] = []
    for i in range(count):
        maker = f"emp-collude-m-{i}"
        checker = f"emp-collude-c-{i}"
        ben = f"ben-attacker-{i:04d}"
        ts_base = pd.Timestamp("2026-11-18T23:30:00Z")  # 02:30 Asia/Amman (UTC+3)
        amt = f"{float(rng.uniform(30000, 90000)):.3f}"
        pid = f"collude-{i:04d}"
        events = [
            {
                "payment_id": pid,
                "type": "CREATED",
                "service_id": "payments_svc",
                "actor_id": maker,
                "op_type": "outgoing_transfer",
                "channel": "swift",
                "amount_jod": amt,
                "beneficiary_id": ben,
                "ts": ts_base,
            },
            {
                "payment_id": pid,
                "type": "VALIDATED",
                "service_id": "payments_svc",
                "actor_id": "payments_svc",
                "op_type": "outgoing_transfer",
                "channel": "swift",
                "amount_jod": amt,
                "beneficiary_id": ben,
                "ts": ts_base + pd.Timedelta(seconds=5),
            },
            {
                "payment_id": pid,
                "type": "APPROVED",
                "service_id": "approvals_svc",
                "actor_id": checker,
                "op_type": "outgoing_transfer",
                "channel": "swift",
                "amount_jod": amt,
                "beneficiary_id": ben,
                "ts": ts_base + pd.Timedelta(seconds=15),
            },
            {
                "payment_id": pid,
                "type": "LIMIT_CHECKED",
                "service_id": "limits_svc",
                "actor_id": "limits_svc",
                "op_type": "outgoing_transfer",
                "channel": "swift",
                "amount_jod": amt,
                "beneficiary_id": ben,
                "ts": ts_base + pd.Timedelta(seconds=25),
            },
        ]
        chains.append(("payments_svc", events))
    return chains


def _write_eval_report(
    report_path: Path,
    calib_scores: np.ndarray,
    calib_details: list[tuple[float, str, list[str]]],
    collusion_scores: np.ndarray,
) -> None:
    pcts = [50, 90, 99, 99.5, 99.9]
    pct_vals = np.percentile(calib_scores, pcts) if calib_scores.size else [0.0] * len(pcts)
    thresholds = [0.95, 0.99, 0.995]

    lines = [
        "# Markov Model Evaluation (`day_13` calibration)",
        "",
        f"Calibration chains: **{len(calib_scores)}** | Collusion probes: **{len(collusion_scores)}**",
        "",
        "## Score Percentiles (normal `day_13`)",
        "",
        "| Percentile | Score |",
        "| --- | --- |",
    ]
    for p, v in zip(pcts, pct_vals, strict=True):
        lines.append(f"| p{p} | {v:.4f} |")

    lines.extend(
        [
            "",
            "## Threshold Analysis",
            "",
            "| Threshold | Normal Hold Rate (`day_13`) | Collusion Detection Rate |",
            "| --- | --- | --- |",
        ]
    )
    for thr in thresholds:
        hold_rate = float(np.mean(calib_scores >= thr)) if calib_scores.size else 0.0
        det_rate = float(np.mean(collusion_scores >= thr)) if collusion_scores.size else 0.0
        lines.append(f"| {thr:.3f} | {hold_rate * 100:.2f}% | {det_rate * 100:.2f}% |")

    lines.extend(["", "## Top 10 Most Anomalous Normal Chains (`day_13`)", ""])
    top10 = sorted(calib_details, key=lambda x: x[0], reverse=True)[:10]
    for rank, (sc, pid, factors) in enumerate(top10, start=1):
        lines.append(f"{rank}. `{pid}` — score `{sc:.4f}` — {', '.join(factors)}")

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Train Markov anomaly model on simulated days")
    parser.add_argument("--data", default="data/sim", help="Directory with day_XX.parquet files")
    parser.add_argument("--train", default="1-12", help="Training day range, e.g. 1-12")
    parser.add_argument("--calib", default="13", help="Calibration day number, e.g. 13")
    parser.add_argument("--out", default="guard/anomaly/models", help="Output models directory")
    parser.add_argument("--report", default="results/markov_eval.md", help="Evaluation report path")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    data_dir = Path(args.data)
    out_dir = Path(args.out)
    train_days = _parse_day_range(args.train)
    calib_days = _parse_day_range(args.calib)

    train_df = _load_days(data_dir, train_days)
    train_chains = _extract_chains(train_df)
    ctx = _build_context(train_chains)

    chains_by_service: dict[str, list[list[str]]] = {}
    for svc, events in train_chains:
        toks = tokenize([SimpleNamespace(**e) for e in events], ctx)  # type: ignore[arg-type]
        chains_by_service.setdefault(svc, []).append(toks)

    model = MarkovModel(alpha=1.0).fit(chains_by_service)
    out_dir.mkdir(parents=True, exist_ok=True)
    model.save(out_dir / "markov.joblib")
    ctx_path = out_dir / "token_context.joblib"
    joblib.dump(ctx, ctx_path)
    update_manifest(out_dir, ctx_path)

    calib_df = _load_days(data_dir, calib_days)
    calib_chains = _extract_chains(calib_df)
    calib_scores_list: list[float] = []
    calib_details: list[tuple[float, str, list[str]]] = []
    for svc, events in calib_chains:
        toks = tokenize([SimpleNamespace(**e) for e in events], ctx)  # type: ignore[arg-type]
        sc, factors = model.score(toks, service_id=svc)
        calib_scores_list.append(sc)
        calib_details.append((sc, str(events[0]["payment_id"]), factors))

    collusion_chains = _make_collusion_chains(count=50, seed=args.seed)
    collusion_scores_list: list[float] = []
    for svc, events in collusion_chains:
        toks = tokenize([SimpleNamespace(**e) for e in events], ctx)  # type: ignore[arg-type]
        sc, _ = model.score(toks, service_id=svc)
        collusion_scores_list.append(sc)

    _write_eval_report(
        Path(args.report),
        np.array(calib_scores_list, dtype=np.float64),
        calib_details,
        np.array(collusion_scores_list, dtype=np.float64),
    )
    print(f"Saved {out_dir / 'markov.joblib'} and {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
