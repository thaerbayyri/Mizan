"""Flow Guard Bank Managers Center (:8501). Owner: AI-1."""

from __future__ import annotations

import html
import os
from decimal import Decimal

import pandas as pd
import streamlit as st

from dashboard.components.helpers import (
    fetch_audit_summary,
    fetch_breaker_state,
    fetch_decisions,
    fetch_recent_ledger,
    fetch_review_queue,
    fetch_signer_stats,
    format_amman_ts,
    format_jod,
    load_baseline_summary,
    load_bench_summary,
    load_guarded_summary,
    reset_breaker,
    sanitize_url,
    submit_review_action,
    verify_audit_chain,
)
from dashboard.components.styles import (
    DASHBOARD_CSS,
    decision_bars_html,
    kpi_strip_html,
    loss_comparison_svg,
    status_badge,
)

DECISION_WINDOW = 100
CHANNEL_LABELS = {"global": "Global", "cliq": "CliQ", "rtgs": "RTGS", "swift": "SWIFT"}
ATTACKER_URL = sanitize_url(os.getenv("ATTACKER_DASHBOARD_URL", "http://localhost:8502"))

st.set_page_config(
    page_title="Flow Guard — Bank Managers Center",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.markdown(DASHBOARD_CSS, unsafe_allow_html=True)

mode = os.getenv("SIGNER_MODE", "guarded").lower()
mode_html = (
    status_badge("Guarded", "guarded")
    if mode == "guarded"
    else status_badge("Legacy (Unguarded)", "legacy")
)

if flash := st.session_state.pop("flash_msg", None):
    kind, text = flash
    getattr(st, kind, st.info)(text)

stats, stats_err = fetch_signer_stats()
decisions, dec_err = fetch_decisions(limit=DECISION_WINDOW)
audit_info, audit_err = fetch_audit_summary()
guarded_summary = load_guarded_summary()
baseline_summary = load_baseline_summary()
bench_summary = load_bench_summary()

protected_total = Decimal(0)
for d in decisions:
    if d.get("decision") in {"BLOCK", "FREEZE"}:
        amt = (d.get("request") or {}).get("amount_jod", "0")
        try:
            protected_total += Decimal(str(amt))
        except (ValueError, ArithmeticError):
            continue

loss_val_str = format_jod(stats.get("loss_jod", "0.000")) if stats else "Unavailable"
loss_float = float(Decimal(str(stats.get("loss_jod", "0")))) if stats else 0.0
det_s = guarded_summary.get("detection_seconds")
det_display = f"{float(det_s):.3f} s" if isinstance(det_s, (int, float)) else "Not run"
p95_ms = bench_summary.get("p95_ms")
det_note = (
    f"Guard p95: {float(p95_ms):.1f} ms"
    if isinstance(p95_ms, (int, float))
    else "From latest benchmark"
)

if audit_info:
    h_str = str(audit_info["head_hash"])
    head_short = f"head: {h_str[:10]}…{h_str[-4:]}" if len(h_str) > 16 else f"head: {h_str}"
    audit_val = f"{audit_info['count']:,} rows"
else:
    head_short = audit_err or "Database unavailable"
    audit_val = "Unavailable"

if stats is None:
    loss_note = stats_err or "Signer telemetry unavailable"
    loss_color = "var(--fg-block)"
elif mode == "guarded":
    loss_note = "Guarded mode active" if loss_float == 0 else "Non-zero loss in guarded mode"
    loss_color = "var(--fg-allow)" if loss_float == 0 else "var(--fg-block)"
else:
    loss_note = "Legacy mode (unguarded)"
    loss_color = "var(--fg-block)"

safe_atk_href = html.escape(ATTACKER_URL, quote=True)
st.markdown(
    f"""
    <div class="fg-card fg-header">
      <div>
        <div class="fg-header-title">
          <h1>Flow Guard — Bank Managers Center</h1>
          {mode_html}
        </div>
        <div class="fg-subtitle">
          Signing Gateway Defense Console · Adversary Console:
          <a href="{safe_atk_href}" target="_blank" rel="noopener noreferrer">{safe_atk_href}</a>
        </div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

for err_msg in (stats_err, dec_err, audit_err):
    if err_msg:
        st.warning(err_msg)

kpis = [
    {
        "label": "Signer Loss (Cumulative)",
        "icon": "⚠",
        "value": loss_val_str,
        "note": loss_note,
        "color": loss_color,
    },
    {
        "label": f"Protected (last {DECISION_WINDOW} decisions)",
        "icon": "🛡",
        "value": format_jod(protected_total) if not dec_err else "Unavailable",
        "note": (
            f"{int(stats.get('settled_count', 0)):,} settled payments total"
            if stats
            else "Signer unavailable"
        ),
    },
    {
        "label": "Detection Time (Benchmark)",
        "icon": "⏱",
        "value": det_display,
        "note": det_note,
        "color": "var(--fg-allow)" if det_display != "Not run" else "var(--fg-muted)",
    },
    {
        "label": "Audit Log",
        "icon": "⛓",
        "value": audit_val,
        "note": head_short,
        "color": "var(--fg-text)" if audit_info else "var(--fg-block)",
    },
]
st.markdown(kpi_strip_html(kpis), unsafe_allow_html=True)

if st.button("↻ Refresh Live Data"):
    st.rerun()

tab_overview, tab_controls, tab_audit = st.tabs(
    ["Overview & Charts", "Circuit Breaker & Review", "Audit Log & Decisions"]
)

with tab_overview:
    col_chart, col_bars = st.columns([7, 5])
    with col_chart:
        base_ref = float(
            baseline_summary.get("loss_jod")
            or baseline_summary.get("accepted_jod")
            or max(loss_float, 0.0)
        )
        st.markdown(loss_comparison_svg(base_ref, loss_float), unsafe_allow_html=True)
    with col_bars:
        st.markdown(
            decision_bars_html(decisions, window_label=f"last {DECISION_WINDOW}"),
            unsafe_allow_html=True,
        )

with tab_controls:
    left, right = st.columns(2)
    with left:
        st.markdown('<h2 class="fg-section-h2">Circuit Breaker</h2>', unsafe_allow_html=True)
        breaker, cb_err = fetch_breaker_state()
        if cb_err or breaker is None:
            st.error(cb_err or "Circuit breaker telemetry unavailable.")
        else:
            global_frozen = bool(breaker.get("global_frozen", False))
            frozen_channels = breaker.get("frozen_channels") or {}
            hold_channels = breaker.get("hold_channels") or {}
            g_kind = "freeze" if global_frozen else "guarded"
            g_lbl = "GLOBAL_FROZEN" if global_frozen else "NORMAL"
            st.markdown(
                f'<div class="fg-ch-card"><div class="fg-ch-name">Global</div>'
                f"{status_badge(g_lbl, g_kind)}</div>",
                unsafe_allow_html=True,
            )
            ch_cols = st.columns(3)
            for idx, ch in enumerate(["cliq", "rtgs", "swift"]):
                if ch in frozen_channels:
                    lbl, kind = "CHANNEL_FROZEN", "freeze"
                elif ch in hold_channels:
                    lbl, kind = "HOLD_NEW", "hold"
                else:
                    lbl, kind = "NORMAL", "guarded"
                ch_cols[idx].markdown(
                    f'<div class="fg-ch-card"><div class="fg-ch-name">{CHANNEL_LABELS[ch]}</div>'
                    f"{status_badge(lbl, kind)}</div>",
                    unsafe_allow_html=True,
                )

        with st.expander("Reset Circuit Breaker (Two Operators Required)"):
            st.caption("Two distinct registered operators must confirm on the same scope.")
            op_id = st.text_input(
                "Operator ID", value="", placeholder="e.g. emp-op-01", key="cb_op_id"
            )
            target_scope = st.selectbox(
                "Scope",
                ["global", "cliq", "rtgs", "swift"],
                format_func=lambda s: CHANNEL_LABELS.get(s, s),
            )
            if st.button("Confirm Operator Reset Vote", use_container_width=True):
                if not op_id.strip():
                    st.error("Enter a non-empty operator ID.")
                else:
                    ok, msg = reset_breaker(op_id.strip(), scope=target_scope)
                    st.session_state["flash_msg"] = (
                        ("success", f"Reset vote accepted: {msg}")
                        if ok
                        else ("error", f"Reset rejected: {msg}")
                    )
                    st.rerun()

    with right:
        st.markdown(
            '<h2 class="fg-section-h2">Human Review Queue (Pending HOLD)</h2>',
            unsafe_allow_html=True,
        )
        reviewer_id = st.text_input(
            "Active Reviewer ID",
            value=st.session_state.get("reviewer_id", ""),
            placeholder="e.g. emp-rev-01",
            key="reviewer_id_input",
        )
        st.session_state["reviewer_id"] = reviewer_id.strip()

        queue, q_err = fetch_review_queue()
        if q_err:
            st.error(q_err)
        elif queue:
            for item in queue[:15]:
                rid = int(item.get("id", 0))
                rc1, rc2, rc3 = st.columns([4, 1, 1])
                codes = list(item.get("reason_codes") or [])
                req_n = 2 if "SENSITIVE_OP" in codes else 1
                got_n = len(item.get("reviewers") or [])
                created = format_amman_ts(item.get("created_at"))
                rc1.write(
                    f"`{item.get('payment_id')}` · {', '.join(codes)} · "
                    f"**{got_n}/{req_n}** approvals · {created}"
                )
                active_reviewer = reviewer_id.strip()
                if rc2.button("Approve", key=f"app-{rid}"):
                    if not active_reviewer:
                        st.error("Enter Reviewer ID first.")
                    else:
                        ok, msg = submit_review_action(rid, "approve", active_reviewer)
                        st.session_state["flash_msg"] = ("success" if ok else "error", msg)
                        st.rerun()
                if rc3.button("Reject", key=f"rej-{rid}"):
                    if not active_reviewer:
                        st.error("Enter Reviewer ID first.")
                    else:
                        ok, msg = submit_review_action(rid, "reject", active_reviewer)
                        st.session_state["flash_msg"] = ("warning" if ok else "error", msg)
                        st.rerun()
        else:
            st.markdown(
                '<div class="fg-empty"><strong>No items pending human review</strong>'
                "<br/>Sensitive operations or unusual sequences appear here with reason codes.</div>",
                unsafe_allow_html=True,
            )

with tab_audit:
    a1, a2 = st.columns([5, 2])
    a1.code(f"head_hash: {audit_info['head_hash'] if audit_info else 'Unavailable'}")
    if a2.button("⛓ Verify Audit Chain", use_container_width=True):
        ok, msg = verify_audit_chain()
        if ok:
            st.success(f"Verified: {msg}")
        else:
            st.error(f"Verification failed: {msg}")

    q = st.text_input("Filter rows by payment ID, decision, channel, or service", value="")
    if decisions:
        rows = [
            {
                "Timestamp (Amman)": format_amman_ts(d.get("ts")),
                "Payment ID": str(d.get("payment_id") or "—"),
                "Service": (d.get("request") or {}).get("service_id", ""),
                "Channel": str((d.get("request") or {}).get("channel", "")).upper(),
                "Amount": format_jod((d.get("request") or {}).get("amount_jod", "0")),
                "Decision": d.get("decision", ""),
                "Reason": "; ".join(d.get("reasons_en") or d.get("reason_codes") or []),
            }
            for d in decisions[:DECISION_WINDOW]
        ]
        if q.strip():
            ql = q.strip().lower()
            rows = [r for r in rows if ql in " ".join(str(v) for v in r.values()).lower()]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        ledger, led_err = fetch_recent_ledger(limit=50)
        if led_err:
            st.error(led_err)
        elif ledger:
            st.info("No guard decisions available yet; showing recent settled ledger entries.")
            rows = [
                {
                    "Timestamp (Amman)": format_amman_ts(r.get("signed_at")),
                    "Payment ID": str(r.get("payment_id", "")),
                    "Channel": str(r.get("channel", "")).upper(),
                    "Amount": format_jod(r.get("amount_jod", "0")),
                    "Beneficiary": r.get("credit_beneficiary", ""),
                    "Mode": r.get("mode", ""),
                }
                for r in ledger
            ]
            if q.strip():
                ql = q.strip().lower()
                rows = [r for r in rows if ql in " ".join(str(v) for v in r.values()).lower()]
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        else:
            st.markdown(
                '<div class="fg-empty">No transactions recorded yet.</div>', unsafe_allow_html=True
            )
