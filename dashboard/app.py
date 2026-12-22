"""Flow Guard Arabic RTL Streamlit Dashboard (Final). Owner: AI-1 (P4-D)."""

from __future__ import annotations

import os
import subprocess
from collections import Counter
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
        padding: 12px 18px;
        border-radius: 10px;
        color: #ffffff;
        font-size: 1.25rem;
        font-weight: 700;
        text-align: center;
        margin-bottom: 14px;
      }
      .mode-legacy { background: #b91c1c; }
      .mode-guarded { background: #15803d; }
      .level-pill {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 999px;
        font-weight: 700;
        color: #fff;
        font-size: 0.9rem;
      }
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

if os.getenv("DEMO_CONTROLS", "0") == "1":
    with st.sidebar:
        st.header("تحكم العرض التجريبي")
        if st.button("تشغيل الحركة الطبيعية"):
            subprocess.Popen(["make", "sim"])
            st.success("تم إرسال أمر تشغيل الحركة الطبيعية.")
        if st.button("تشغيل الهجوم"):
            subprocess.Popen(["make", "guarded"])
            st.warning("تم إرسال أمر تشغيل الهجوم.")
        if st.button("تحديث البيانات"):
            st.rerun()

st.title("حارس تسلسل العمليات — لوحة المراقبة الحية")

stats = fetch_signer_stats()
decisions = fetch_decisions(limit=100)

protected_total = Decimal(0)
for d in decisions:
    if d.get("decision") in {"BLOCK", "FREEZE"}:
        amt = (d.get("request") or {}).get("amount_jod", "0")
        try:
            protected_total += Decimal(str(amt))
        except (ValueError, ArithmeticError):
            continue

col1, col2, col3, col4 = st.columns(4)
col1.metric("المبلغ المسروق", format_jod(stats.get("loss_jod", "0.000")))
col2.metric("المبلغ الذي تمت حمايته", format_jod(protected_total))
col3.metric("عدد العمليات المسوّاة", f"{int(stats.get('settled_count', 0)):,}")
col4.metric("عدد القرارات المسجّلة", f"{len(decisions):,}")

chart_col1, chart_col2 = st.columns(2)
with chart_col1:
    st.subheader("معدل القرارات حسب النوع")
    if decisions:
        counts = Counter(str(d.get("decision", "UNKNOWN")) for d in decisions)
        chart_df = pd.DataFrame(
            {"النوع": list(counts.keys()), "العدد": list(counts.values())}
        ).set_index("النوع")
        st.bar_chart(chart_df, horizontal=True)
    else:
        st.info("لا توجد قرارات بعد لعرض المخطط.")

with chart_col2:
    st.subheader("الخسارة التراكمية (د.أ)")
    loss_val = float(Decimal(str(stats.get("loss_jod", "0"))))
    st.line_chart(pd.DataFrame({"الخسارة (د.أ)": [0.0, loss_val]}))

st.divider()

# Circuit breaker panel
st.subheader("قاطع الدائرة (Circuit Breaker)")
breaker = fetch_breaker_state()
global_frozen = bool(breaker.get("global_frozen", False))
frozen_channels = breaker.get("frozen_channels") or {}
hold_channels = breaker.get("hold_channels") or {}

bcol1, bcol2, bcol3, bcol4 = st.columns(4)
global_color = "#991b1b" if global_frozen else "#15803d"
global_label = "GLOBAL_FROZEN" if global_frozen else "NORMAL"
bcol1.markdown(
    f'المستوى العام: <span class="level-pill" style="background:{global_color}">{global_label}</span>',
    unsafe_allow_html=True,
)
for idx, ch in enumerate(["cliq", "rtgs", "swift"]):
    col = [bcol2, bcol3, bcol4][idx]
    if ch in frozen_channels:
        lbl, clr = "CHANNEL_FROZEN", "#dc2626"
    elif ch in hold_channels:
        lbl, clr = "HOLD_NEW", "#d97706"
    else:
        lbl, clr = "NORMAL", "#15803d"
    col.markdown(
        f'القناة `{ch}`: <span class="level-pill" style="background:{clr}">{lbl}</span>',
        unsafe_allow_html=True,
    )

with st.expander("إعادة ضبط قاطع الدائرة (يتطلب مشغّلَين اثنين)"):
    op1 = st.text_input("معرّف المشغّل الأول", value="op-1")
    op2 = st.text_input("معرّف المشغّل الثاني", value="op-2")
    target_ch = st.selectbox("النطاق", ["الكل (global)", "cliq", "rtgs", "swift"])
    if st.button("إعادة تشغيل بمشغّلَين"):
        ch_arg = None if target_ch.startswith("الكل") else target_ch
        ok1, msg1 = reset_breaker(op1, ch_arg)
        ok2, msg2 = reset_breaker(op2, ch_arg)
        if ok1 and ok2:
            st.success("تمت إعادة ضبط قاطع الدائرة بنجاح.")
        else:
            st.error(f"فشل إعادة الضبط: {msg1} | {msg2}")

st.divider()

# Review queue panel
st.subheader("قائمة المراجعة البشرية (Pending HOLD)")
queue = fetch_review_queue()
if queue:
    for item in queue[:10]:
        rid = int(item.get("id", 0))
        rcol1, rcol2, rcol3 = st.columns([4, 1, 1])
        rcol1.write(
            f"الدفعة `{item.get('payment_id')}` — الأسباب: {', '.join(item.get('reason_codes') or [])}"
        )
        reviewer = st.session_state.get("reviewer_id", "rev-1")
        if rcol2.button("موافقة", key=f"app-{rid}"):
            ok, msg = submit_review_action(rid, "approve", reviewer)
            st.success("تمت الموافقة") if ok else st.error(msg)
        if rcol3.button("رفض", key=f"rej-{rid}"):
            ok, msg = submit_review_action(rid, "reject", reviewer)
            st.warning("تم الرفض") if ok else st.error(msg)
else:
    st.info("لا توجد عمليات بانتظار المراجعة البشرية حالياً.")

st.divider()

# Audit panel
st.subheader("سجل التدقيق المتسلسل (Audit Log)")
audit_info = fetch_audit_summary()
acol1, acol2, acol3 = st.columns([2, 4, 2])
acol1.metric("عدد صفوف التدقيق", f"{audit_info['count']:,}")
acol2.code(f"head_hash: {audit_info['head_hash']}")
if acol3.button("التحقق من سلامة السجل"):
    ok, msg = verify_audit_chain()
    st.success(msg) if ok else st.error(msg)

st.divider()

st.subheader("آخر 50 قراراً / عملية")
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
        for d in decisions[:50]
    ]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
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
