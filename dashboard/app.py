"""Flow Guard Arabic RTL Streamlit Dashboard (v1). Owner: AI-1 (P2-J)."""

from __future__ import annotations

import os
import time
from decimal import Decimal

import pandas as pd
import streamlit as st

from dashboard.components.helpers import (
    fetch_decisions,
    fetch_recent_ledger,
    fetch_signer_stats,
    format_jod,
)

st.set_page_config(page_title="حارس تسلسل العمليات — Flow Guard", layout="wide")

st.markdown(
    """
    <style>
      html, body, [class*="css"], .stApp {
        direction: rtl;
        text-align: right;
        font-family: "Segoe UI", Tahoma, Arial, sans-serif;
      }
      .mode-banner {
        padding: 14px 20px;
        border-radius: 10px;
        color: #ffffff;
        font-size: 1.35rem;
        font-weight: 700;
        text-align: center;
        margin-bottom: 18px;
      }
      .mode-legacy { background: #b91c1c; }
      .mode-guarded { background: #15803d; }
    </style>
    """,
    unsafe_allow_html=True,
)

mode = os.getenv("SIGNER_MODE", "legacy").lower()
if mode == "guarded":
    st.markdown(
        '<div class="mode-banner mode-guarded">الوضع: محمي بالحارس (Guarded)</div>',
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        '<div class="mode-banner mode-legacy">الوضع: بدون حارس (Legacy)</div>',
        unsafe_allow_html=True,
    )

st.title("حارس تسلسل العمليات — لوحة المراقبة الحية")

stats = fetch_signer_stats()
decisions = fetch_decisions(limit=50)

protected_total = Decimal(0)
for d in decisions:
    if d.get("decision") in {"BLOCK", "FREEZE"}:
        amt = (d.get("request") or {}).get("amount_jod", "0")
        try:
            protected_total += Decimal(str(amt))
        except (ValueError, ArithmeticError):
            continue

col1, col2, col3 = st.columns(3)
col1.metric("المبلغ المسروق", format_jod(stats.get("loss_jod", "0.000")))
col2.metric("المبلغ الذي تمت حمايته", format_jod(protected_total))
col3.metric("عدد العمليات", f"{int(stats.get('settled_count', 0)):,}")

st.subheader("آخر 50 قراراً / عملية")

DECISION_COLORS = {
    "ALLOW": "#dcfce7",
    "HOLD": "#fef3c7",
    "BLOCK": "#fee2e2",
    "FREEZE": "#991b1b",
}

if decisions:
    rows = [
        {
            "الوقت": d.get("ts", ""),
            "الخدمة": (d.get("request") or {}).get("service_id", ""),
            "القناة": (d.get("request") or {}).get("channel", ""),
            "المبلغ": format_jod((d.get("request") or {}).get("amount_jod", "0")),
            "القرار": d.get("decision", ""),
            "السبب": "؛ ".join(d.get("reasons_ar") or d.get("reason_codes") or []),
        }
        for d in decisions
    ]
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)
else:
    ledger = fetch_recent_ledger(limit=50)
    if ledger:
        rows = [
            {
                "الوقت": str(r.get("signed_at", "")),
                "الدفعة": str(r.get("payment_id", "")),
                "القناة": r.get("channel", ""),
                "المبلغ": format_jod(r.get("amount_jod", "0")),
                "المستفيد": r.get("credit_beneficiary", ""),
                "الوضع": r.get("mode", ""),
            }
            for r in ledger
        ]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.info("لا توجد عمليات مسجلة بعد.")

time.sleep(1.0)
st.rerun()
