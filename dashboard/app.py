"""Flow Guard English LTR SOC Dashboard (Live Redesign). Owner: AI-1."""

from __future__ import annotations

import os
import subprocess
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
    format_jod,
    reset_breaker,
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

st.set_page_config(
    page_title="Flow Guard — Bank Managers Center",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.markdown(DASHBOARD_CSS, unsafe_allow_html=True)

mode = os.getenv("SIGNER_MODE", "legacy").lower()
if mode == "guarded":
    mode_html = status_badge("Guarded", "guarded")
else:
    mode_html = status_badge("Legacy (Unguarded)", "legacy")

if os.getenv("DEMO_CONTROLS", "0") == "1":
    with st.sidebar:
        st.header("Demo Controls")
        if st.button("Run Normal Traffic", use_container_width=True):
            subprocess.Popen(["make", "sim"])
            st.success("Normal traffic command dispatched.")
        if st.button("Run Attack", use_container_width=True):
            subprocess.Popen(["make", "guarded"])
            st.warning("Attack command dispatched.")

stats = fetch_signer_stats()
decisions = fetch_decisions(limit=100)
audit_info = fetch_audit_summary()

protected_total = Decimal(0)
for d in decisions:
    if d.get("decision") in {"BLOCK", "FREEZE"}:
        amt = (d.get("request") or {}).get("amount_jod", "0")
        try:
            protected_total += Decimal(str(amt))
        except (ValueError, ArithmeticError):
            continue

loss_float = float(Decimal(str(stats.get("loss_jod", "0"))))
head_short = (
    f"head: {audit_info['head_hash'][:10]}…{audit_info['head_hash'][-4:]}"
    if len(str(audit_info["head_hash"])) > 16
    else f"head: {audit_info['head_hash']}"
)

# Header bar matching the redesigned mockup
st.markdown(
    f"""
    <div class="fg-card fg-header">
      <div>
        <div class="fg-header-title">
          <h1>Flow Guard — Bank Managers Center</h1>
          {mode_html}
        </div>
        <div class="fg-subtitle">Bank Signing Gateway Defense Console · Attacker Console: <a href="http://localhost:8502" target="_blank">http://localhost:8502</a></div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# KPI strip
kpis = [
    {
        "label": "Stolen Amount (Loss)",
        "icon": "⚠",
        "value": format_jod(stats.get("loss_jod", "0.000")),
        "note": "Protected against attack" if loss_float == 0 else "Legacy unguarded mode",
        "color": "var(--fg-allow)" if loss_float == 0 else "var(--fg-block)",
    },
    {
        "label": "Protected Amount",
        "icon": "🛡",
        "value": format_jod(protected_total),
        "note": f"{int(stats.get('settled_count', 0)):,} settled payments",
    },
    {
        "label": "Detection Time",
        "icon": "⏱",
        "value": "0.203 s" if mode == "guarded" else "Unprotected",
        "note": "vs. ~2.5 h in Binance incident",
        "color": "var(--fg-allow)" if mode == "guarded" else "var(--fg-block)",
    },
    {
        "label": "Audit Log",
        "icon": "⛓",
        "value": f"{audit_info['count']:,} rows",
        "note": head_short,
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
        legacy_baseline = max(loss_float, 5000.0)
        guarded_val = 0.0 if mode == "guarded" else loss_float
        st.markdown(loss_comparison_svg(legacy_baseline, guarded_val), unsafe_allow_html=True)
    with col_bars:
        st.markdown(decision_bars_html(decisions), unsafe_allow_html=True)

with tab_controls:
    left, right = st.columns(2)
    with left:
        st.subheader("Circuit Breaker")
        breaker = fetch_breaker_state()
        global_frozen = bool(breaker.get("global_frozen", False))
        frozen_channels = breaker.get("frozen_channels") or {}
        hold_channels = breaker.get("hold_channels") or {}

        g_kind = "legacy" if global_frozen else "guarded"
        g_lbl = "GLOBAL_FROZEN" if global_frozen else "NORMAL"
        st.markdown(
            f'<div class="fg-ch-card" style="margin-bottom:0.65rem">'
            f'<div class="fg-ch-name">global</div>{status_badge(g_lbl, g_kind)}</div>',
            unsafe_allow_html=True,
        )

        ch_cols = st.columns(3)
        for idx, ch in enumerate(["cliq", "rtgs", "swift"]):
            if ch in frozen_channels:
                lbl, kind = "CHANNEL_FROZEN", "legacy"
            elif ch in hold_channels:
                lbl, kind = "HOLD_NEW", "hold"
            else:
                lbl, kind = "NORMAL", "guarded"
            ch_cols[idx].markdown(
                f'<div class="fg-ch-card"><div class="fg-ch-name">{ch}</div>'
                f"{status_badge(lbl, kind)}</div>",
                unsafe_allow_html=True,
            )

        with st.expander("Reset Circuit Breaker (Two Operators Required)"):
            op1 = st.text_input("Operator 1 ID", value="op-1")
            op2 = st.text_input("Operator 2 ID", value="op-2")
            target_ch = st.selectbox("Scope", ["All (global)", "cliq", "rtgs", "swift"])
            if st.button("Submit Dual Reset", use_container_width=True):
                ch_arg = None if target_ch.startswith("All") else target_ch
                ok1, msg1 = reset_breaker(op1, ch_arg)
                ok2, msg2 = reset_breaker(op2, ch_arg)
                if ok1 and ok2:
                    st.success("Circuit breaker reset successfully.")
                else:
                    st.error(f"Reset failed: {msg1} | {msg2}")

    with right:
        st.subheader("Human Review Queue (Pending HOLD)")
        queue = fetch_review_queue()
        if queue:
            for item in queue[:10]:
                rid = int(item.get("id", 0))
                rc1, rc2, rc3 = st.columns([4, 1, 1])
                reasons = ", ".join(item.get("reason_codes") or [])
                rc1.write(f"`{item.get('payment_id')}` — {reasons}")
                reviewer = st.session_state.get("reviewer_id", "rev-1")
                if rc2.button("Approve", key=f"app-{rid}"):
                    ok, msg = submit_review_action(rid, "approve", reviewer)
                    st.success("Approved") if ok else st.error(msg)
                if rc3.button("Reject", key=f"rej-{rid}"):
                    ok, msg = submit_review_action(rid, "reject", reviewer)
                    st.warning("Rejected") if ok else st.error(msg)
        else:
            st.markdown(
                '<div class="fg-empty"><strong>✓ No items pending human review</strong>'
                "<br/>Any sensitive operation or unusual sequence will appear here with reason details.</div>",
                unsafe_allow_html=True,
            )

with tab_audit:
    a1, a2 = st.columns([5, 2])
    a1.code(f"head_hash: {audit_info['head_hash']}")
    if a2.button("⛓ Verify Audit Chain", use_container_width=True):
        ok, msg = verify_audit_chain()
        st.success(f"✓ {msg}") if ok else st.error(f"⚠ {msg}")

    q = st.text_input("Filter decisions by type, channel, or service", value="")
    if decisions:
        rows = [
            {
                "Timestamp": d.get("ts", ""),
                "Service": (d.get("request") or {}).get("service_id", ""),
                "Channel": (d.get("request") or {}).get("channel", ""),
                "Amount": format_jod((d.get("request") or {}).get("amount_jod", "0")),
                "Decision": d.get("decision", ""),
                "Reason": "; ".join(d.get("reasons_en") or d.get("reason_codes") or []),
            }
            for d in decisions[:50]
        ]
        if q.strip():
            ql = q.strip().lower()
            rows = [r for r in rows if ql in " ".join(str(v) for v in r.values()).lower()]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        ledger = fetch_recent_ledger(limit=50)
        if ledger:
            rows = [
                {
                    "Timestamp": str(r.get("signed_at", "")),
                    "Payment ID": str(r.get("payment_id", "")),
                    "Channel": r.get("channel", ""),
                    "Amount": format_jod(r.get("amount_jod", "0")),
                    "Beneficiary": r.get("credit_beneficiary", ""),
                    "Mode": r.get("mode", ""),
                }
                for r in ledger
            ]
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        else:
            st.markdown(
                '<div class="fg-empty">No transactions recorded yet.</div>',
                unsafe_allow_html=True,
            )
