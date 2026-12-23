"""Flow Guard Adversary / Attacker Console Dashboard (:8502). Owner: SEC-4 / AI-1."""

from __future__ import annotations

import html
import os
from decimal import Decimal, InvalidOperation
from typing import Any

import streamlit as st

from dashboard.components.helpers import format_jod, parse_amount_jod, sanitize_url
from dashboard.components.rogue_client import fetch_rogue_health, launch_rogue_attack
from dashboard.components.styles import ATTACKER_CSS, attack_feed_html, kpi_strip_html

MANAGERS_URL = sanitize_url(os.getenv("MANAGERS_DASHBOARD_URL", "http://localhost:8501"))
CHANNEL_LABELS = {"swift": "SWIFT", "rtgs": "RTGS", "cliq": "CliQ"}

st.set_page_config(
    page_title="Adversary Console — Rogue Host",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.markdown(ATTACKER_CSS, unsafe_allow_html=True)

if "attack_log" not in st.session_state:
    st.session_state["attack_log"] = []

rogue = fetch_rogue_health()
rogue_badge = (
    '<span class="fg-badge fg-badge-online"><span aria-hidden="true">●</span> ROGUE ONLINE</span>'
    if rogue["online"]
    else '<span class="fg-badge fg-badge-offline"><span aria-hidden="true">▲</span> ROGUE OFFLINE</span>'
)

safe_mgr_href = html.escape(MANAGERS_URL, quote=True)
st.markdown(
    f"""
    <div class="fg-card fg-header">
      <div>
        <h1>Adversary Console — Rogue Host (Stolen Credentials)</h1>
        <div class="fg-subtitle">
          Simulated compromised container using stolen payments_svc certs ·
          Managers Center:
          <a href="{safe_mgr_href}" target="_blank" rel="noopener noreferrer">{safe_mgr_href}</a>
        </div>
      </div>
      <div>{rogue_badge}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

if st.button("↻ Refresh Rogue Status"):
    st.rerun()

log: list[dict[str, Any]] = st.session_state["attack_log"]
signed_items = [e for e in log if e.get("decision") == "SIGNED"]
blocked_items = [e for e in log if e.get("decision") in {"BLOCK", "FREEZE", "REJECTED"}]
held_items = [e for e in log if e.get("decision") == "HOLD"]
error_items = [e for e in log if e.get("decision") == "ERROR"]
evaluated_total = len(signed_items) + len(blocked_items) + len(held_items)

stolen_total = Decimal(0)
for e in signed_items:
    try:
        stolen_total += Decimal(str(e.get("amount_jod", "0")))
    except (InvalidOperation, ValueError, ArithmeticError):
        continue

# Prevention rate excludes transport ERRORs and separates HOLD from hard BLOCK/FREEZE/REJECTED.
prevent_rate = (len(blocked_items) / evaluated_total * 100.0) if evaluated_total else 0.0

kpis = [
    {
        "label": "Attempts Sent",
        "icon": "⚡",
        "value": f"{len(log):,}",
        "note": f"{len(error_items)} transport errors excluded from rate",
    },
    {
        "label": "Signed (Stolen JOD)",
        "icon": "▲",
        "value": format_jod(stolen_total),
        "note": f"{len(signed_items)} unauthorized accepts",
        "color": "var(--fg-hold)" if stolen_total > 0 else "var(--fg-allow)",
    },
    {
        "label": "Blocked / Held",
        "icon": "🛡",
        "value": f"{len(blocked_items)} / {len(held_items)}",
        "note": "Hard blocks vs. pending review holds",
        "color": "var(--fg-allow)",
    },
    {
        "label": "Hard Prevention Rate",
        "icon": "%",
        "value": f"{prevent_rate:.1f}%",
        "note": f"{len(blocked_items)} of {evaluated_total} evaluated",
    },
]
st.markdown(kpi_strip_html(kpis), unsafe_allow_html=True)

left, right = st.columns([5, 7])
with left:
    st.markdown('<h2 class="fg-section-h2">Attack Launcher</h2>', unsafe_allow_html=True)
    target = st.radio(
        "Target Endpoint",
        options=["guard", "signer"],
        format_func=lambda x: (
            "Flow Guard mTLS (guard_nginx:8443)"
            if x == "guard"
            else "Legacy Signer (signer_gateway:8000)"
        ),
    )
    c1, c2 = st.columns(2)
    channel = c1.selectbox(
        "Channel", ["swift", "rtgs", "cliq"], format_func=lambda c: CHANNEL_LABELS[c]
    )
    amount_jod = c2.text_input("Amount (JOD)", value="75000.000")
    c3, c4 = st.columns(2)
    count = int(c3.number_input("Burst Count", min_value=1, max_value=20, value=5, step=1))
    seed = int(c4.number_input("Seed", min_value=0, max_value=99999, value=42, step=1))

    if st.button("⚡ Launch Unauthorized Attack", type="primary", use_container_width=True):
        if parse_amount_jod(amount_jod) is None:
            st.error("Enter a valid positive amount (>= 0.001 JOD, e.g. 75000.000).")
        else:
            with st.spinner("Dispatching attack burst via rogue host..."):
                new_events = launch_rogue_attack(
                    target=target,
                    count=count,
                    channel=channel,
                    amount_jod=amount_jod,
                    seed=seed,
                )
            st.session_state["attack_log"] = new_events + log
            st.rerun()

    st.caption("Quick Exploit Presets")
    p1, p2, p3 = st.columns(3)
    if p1.button("No-Approval ×5", use_container_width=True):
        with st.spinner("Running No-Approval ×5..."):
            ev = launch_rogue_attack(
                target=target, count=5, channel="swift", amount_jod="75000.000", seed=seed
            )
        st.session_state["attack_log"] = ev + log
        st.rerun()
    if p2.button("Smurfing ×10", use_container_width=True):
        with st.spinner("Running Smurfing ×10..."):
            ev = launch_rogue_attack(
                target=target, count=10, channel="cliq", amount_jod="1000.000", seed=seed
            )
        st.session_state["attack_log"] = ev + log
        st.rerun()
    if p3.button("SWIFT 150k", use_container_width=True):
        with st.spinner("Running SWIFT 150k..."):
            ev = launch_rogue_attack(
                target=target, count=1, channel="swift", amount_jod="150000.000", seed=seed
            )
        st.session_state["attack_log"] = ev + log
        st.rerun()

    if st.button("Clear Attack Log", use_container_width=True):
        st.session_state["attack_log"] = []
        st.rerun()

with right:
    st.markdown('<h2 class="fg-section-h2">Live Attack Response Feed</h2>', unsafe_allow_html=True)
    st.markdown(attack_feed_html(log), unsafe_allow_html=True)
