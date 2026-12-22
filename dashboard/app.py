"""Flow Guard Bank Managers Center (:8501). Owner: AI-1."""

from __future__ import annotations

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
    format_jod,
    load_baseline_summary,
    load_guarded_summary,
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

DECISION_WINDOW = 100
ATTACKER_URL = os.getenv("ATTACKER_DASHBOARD_URL", "http://localhost:8502")

st.set_page_config(
    page_title="Flow Guard — Bank Managers Center",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.markdown(DASHBOARD_CSS, unsafe_allow_html=True)

mode = os.getenv("SIGNER_MODE", "legacy").lower()
mode_html = (
    status_badge("Guarded", "guarded")
    if mode == "guarded"
    else status_badge("Legacy (Unguarded)", "legacy")
)

if os.getenv("DEMO_CONTROLS", "0") == "1":
    with st.sidebar:
        st.header("Demo Controls")
        st.info(
            "Run live traffic or attacks from the host terminal with `make sim` / `make guarded`, or use the Attacker Console."
        )

stats = fetch_signer_stats()
decisions = fetch_decisions(limit=DECISION_WINDOW)
audit_info = fetch_audit_summary()
guarded_summary = load_guarded_summary()
baseline_summary = load_baseline_summary()

protected_total = Decimal(0)
for d in decisions:
    if d.get("decision") in {"BLOCK", "FREEZE"}:
        amt = (d.get("request") or {}).get("amount_jod", "0")
        try:
            protected_total += Decimal(str(amt))
        except (ValueError, ArithmeticError):
            continue

loss_float = float(Decimal(str(stats.get("loss_jod", "0"))))
det_s = guarded_summary.get("detection_seconds")
det_display = f"{float(det_s):.3f} s" if isinstance(det_s, (int, float)) else "—"
det_note = "from results/guarded.json" if det_display != "—" else "run scripts/run_guarded.py"

head_short = (
    f"head: {audit_info['head_hash'][:10]}…{audit_info['head_hash'][-4:]}"
    if len(str(audit_info["head_hash"])) > 16
    else f"head: {audit_info['head_hash']}"
)

if mode == "guarded":
    loss_note = "Guarded mode active" if loss_float == 0 else "Non-zero loss in guarded mode!"
    loss_color = "var(--fg-allow)" if loss_float == 0 else "var(--fg-block)"
else:
    loss_note = "Legacy mode (unguarded)"
    loss_color = "var(--fg-block)"

st.markdown(
    f"""
    <div class="fg-card fg-header">
      <div>
        <div class="fg-header-title">
          <h1>Flow Guard — Bank Managers Center</h1>
          {mode_html}
        </div>
        <div class="fg-subtitle">
          Bank Signing Gateway Defense Console · Attacker Console:
          <a href="{ATTACKER_URL}" target="_blank">{ATTACKER_URL}</a>
        </div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

kpis = [
    {
        "label": "Signer Loss (Cumulative)",
        "icon": "⚠",
        "value": format_jod(stats.get("loss_jod", "0.000")),
        "note": loss_note,
        "color": loss_color,
    },
    {
        "label": f"Protected (last {DECISION_WINDOW} decisions)",
        "icon": "🛡",
        "value": format_jod(protected_total),
        "note": f"{int(stats.get('settled_count', 0)):,} settled payments total",
    },
    {
        "label": "Detection Time (Benchmark)",
        "icon": "⏱",
        "value": det_display,
        "note": det_note,
        "color": "var(--fg-allow)" if det_display != "—" else "var(--fg-muted)",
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
        base_ref = float(
            baseline_summary.get("loss_jod")
            or baseline_summary.get("total_loss_jod")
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
            st.caption("Each operator confirms separately. Two distinct operator IDs are required.")
            op_id = st.text_input("Operator ID", value="", placeholder="e.g. op-1", key="cb_op_id")
            target_scope = st.selectbox("Scope", ["global", "cliq", "rtgs", "swift"])
            if st.button("Confirm Operator Reset Vote", use_container_width=True):
                if not op_id.strip():
                    st.error("Enter a non-empty operator ID.")
                else:
                    ok, msg = reset_breaker(op_id.strip(), scope=target_scope)
                    st.success(f"Vote recorded: {msg}") if ok else st.error(f"Reset failed: {msg}")

    with right:
        st.subheader("Human Review Queue (Pending HOLD)")
        reviewer_id = st.text_input(
            "Active Reviewer ID",
            value=st.session_state.get("reviewer_id", ""),
            placeholder="e.g. rev-1",
            key="reviewer_id_input",
        )
        if reviewer_id.strip():
            st.session_state["reviewer_id"] = reviewer_id.strip()

        queue = fetch_review_queue()
        if queue:
            for item in queue[:10]:
                rid = int(item.get("id", 0))
                rc1, rc2, rc3 = st.columns([4, 1, 1])
                reasons = ", ".join(item.get("reason_codes") or [])
                rc1.write(f"`{item.get('payment_id')}` — {reasons}")
                active_reviewer = reviewer_id.strip()
                if rc2.button("Approve", key=f"app-{rid}"):
                    if not active_reviewer:
                        st.error("Enter Reviewer ID first.")
                    else:
                        ok, msg = submit_review_action(rid, "approve", active_reviewer)
                        st.success("Approved") if ok else st.error(msg)
                if rc3.button("Reject", key=f"rej-{rid}"):
                    if not active_reviewer:
                        st.error("Enter Reviewer ID first.")
                    else:
                        ok, msg = submit_review_action(rid, "reject", active_reviewer)
                        st.warning("Rejected") if ok else st.error(msg)
        else:
            st.markdown(
                '<div class="fg-empty"><strong>✓ No items pending human review</strong>'
                "<br/>Sensitive operations or unusual sequences appear here with reason codes.</div>",
                unsafe_allow_html=True,
            )

with tab_audit:
    a1, a2 = st.columns([5, 2])
    a1.code(f"head_hash: {audit_info['head_hash']}")
    if a2.button("⛓ Verify Audit Chain", use_container_width=True):
        ok, msg = verify_audit_chain()
        st.success(f"✓ {msg}") if ok else st.error(f"⚠ {msg}")

    q = st.text_input("Filter rows by decision, channel, service, or payment ID", value="")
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
        st.info("No guard decisions available — showing fallback rows from the `ledger` table.")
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
            if q.strip():
                ql = q.strip().lower()
                rows = [r for r in rows if ql in " ".join(str(v) for v in r.values()).lower()]
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        else:
            st.markdown(
                '<div class="fg-empty">No transactions recorded yet.</div>',
                unsafe_allow_html=True,
            )
