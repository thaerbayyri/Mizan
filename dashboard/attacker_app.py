"""Flow Guard Adversary / Attacker Console Dashboard (:8502). Owner: SEC-4 / AI-1."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

import streamlit as st

from dashboard.components.helpers import (
    fetch_rogue_health,
    format_jod,
    launch_rogue_attack,
)
from dashboard.components.styles import ATTACKER_CSS, attack_feed_html

st.set_page_config(
    page_title="Adversary Console — Rogue Host",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.markdown(ATTACKER_CSS, unsafe_allow_html=True)

if "attack_log" not in st.session_state:
    st.session_state["attack_log"] = []

rogue = fetch_rogue_health()
if rogue["online"]:
    rogue_badge = '<span class="atk-badge atk-badge-online" role="status">● ROGUE ONLINE</span>'
else:
    rogue_badge = '<span class="atk-badge atk-badge-offline" role="status">▲ ROGUE OFFLINE</span>'

st.markdown(
    f"""
    <div class="atk-card atk-header">
      <div>
        <h1>Adversary Console — Rogue Host (Stolen Credentials)</h1>
        <div class="atk-subtitle">
          Simulated compromised container using stolen payments_svc certs ·
          Managers Center: <a href="http://localhost:8501" target="_blank" style="color:#60a5fa">http://localhost:8501</a>
        </div>
      </div>
      <div>{rogue_badge}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

log: list[dict[str, Any]] = st.session_state["attack_log"]
total_attempts = len(log)
signed_items = [e for e in log if e.get("decision") == "SIGNED"]
blocked_items = [e for e in log if e.get("decision") in {"BLOCK", "HOLD", "FREEZE", "REJECTED"}]
stolen_total = sum((Decimal(str(e.get("amount_jod", "0"))) for e in signed_items), Decimal(0))
block_rate = (len(blocked_items) / total_attempts * 100.0) if total_attempts else 0.0

st.markdown(
    f"""
    <div class="atk-kpi-grid">
      <div class="atk-card" style="margin-bottom:0">
        <div style="font-size:0.75rem;color:var(--atk-muted)">ATTEMPTS SENT</div>
        <div style="font-size:1.45rem;font-weight:700;font-family:monospace">{total_attempts:,}</div>
      </div>
      <div class="atk-card" style="margin-bottom:0">
        <div style="font-size:0.75rem;color:var(--atk-muted)">SUCCEEDED (STOLEN JOD)</div>
        <div style="font-size:1.45rem;font-weight:700;font-family:monospace;color:var(--atk-amber)">{format_jod(stolen_total)}</div>
      </div>
      <div class="atk-card" style="margin-bottom:0">
        <div style="font-size:0.75rem;color:var(--atk-muted)">BLOCKED BY GUARD</div>
        <div style="font-size:1.45rem;font-weight:700;font-family:monospace;color:var(--atk-green)">{len(blocked_items):,}</div>
      </div>
      <div class="atk-card" style="margin-bottom:0">
        <div style="font-size:0.75rem;color:var(--atk-muted)">BLOCK RATE</div>
        <div style="font-size:1.45rem;font-weight:700;font-family:monospace">{block_rate:.1f}%</div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

left, right = st.columns([5, 7])
with left:
    st.subheader("Attack Launcher")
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
    channel = c1.selectbox("Channel", ["swift", "rtgs", "cliq"])
    amount_jod = c2.text_input("Amount (JOD)", value="75000.000")
    c3, c4 = st.columns(2)
    count = int(c3.number_input("Burst Count", min_value=1, max_value=50, value=5, step=1))
    seed = int(c4.number_input("Seed", min_value=0, max_value=99999, value=42, step=1))

    if st.button("⚡ Launch Unauthorized Attack", type="primary", use_container_width=True):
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
    if p1.button("Binance Replay", use_container_width=True):
        ev = launch_rogue_attack(
            target=target, count=5, channel="swift", amount_jod="75000.000", seed=seed
        )
        st.session_state["attack_log"] = ev + log
        st.rerun()
    if p2.button("Smurfing ×10", use_container_width=True):
        ev = launch_rogue_attack(
            target=target, count=10, channel="cliq", amount_jod="1000.000", seed=seed
        )
        st.session_state["attack_log"] = ev + log
        st.rerun()
    if p3.button("SWIFT 150k", use_container_width=True):
        ev = launch_rogue_attack(
            target=target, count=1, channel="swift", amount_jod="150000.000", seed=seed
        )
        st.session_state["attack_log"] = ev + log
        st.rerun()

    if st.button("Clear Attack Log", use_container_width=True):
        st.session_state["attack_log"] = []
        st.rerun()

with right:
    st.subheader("Live Attack Response Feed")
    st.markdown(attack_feed_html(log), unsafe_allow_html=True)
