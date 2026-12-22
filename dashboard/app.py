"""Flow Guard Arabic RTL SOC Dashboard (Redesigned). Owner: AI-1."""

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
from dashboard.components.styles import DASHBOARD_CSS, status_badge

st.set_page_config(
    page_title="حارس تسلسل العمليات — Flow Guard",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.markdown(DASHBOARD_CSS, unsafe_allow_html=True)

mode = os.getenv("SIGNER_MODE", "legacy").lower()
if mode == "guarded":
    mode_html = status_badge("محمي بالحارس (Guarded)", "guarded")
else:
    mode_html = status_badge("بدون حارس (Legacy)", "legacy")

if os.getenv("DEMO_CONTROLS", "0") == "1":
    with st.sidebar:
        st.header("تحكم العرض التجريبي")
        if st.button("تشغيل الحركة الطبيعية", use_container_width=True):
            subprocess.Popen(["make", "sim"])
            st.success("تم إرسال أمر الحركة الطبيعية.")
        if st.button("تشغيل الهجوم", use_container_width=True):
            subprocess.Popen(["make", "guarded"])
            st.warning("تم إرسال أمر الهجوم.")

st.markdown(
    f"""
    <div class="fg-header">
      <div>
        <h1>حارس تسلسل العمليات — Mizan</h1>
        <div class="fg-subtitle">مركز مراقبة بوابة التوقيع المصرفية · واجهة عربية RTL</div>
      </div>
      <div>{mode_html}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

if st.button("↻ تحديث البيانات الحية"):
    st.rerun()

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

k1, k2, k3, k4 = st.columns(4)
k1.metric("المبلغ المسروق", format_jod(stats.get("loss_jod", "0.000")))
k2.metric("المبلغ المحمي", format_jod(protected_total))
k3.metric("العمليات المسوّاة", f"{int(stats.get('settled_count', 0)):,}")
k4.metric("صفوف سجل التدقيق", f"{audit_info['count']:,}")

tab_overview, tab_controls, tab_audit = st.tabs(
    ["نظرة عامة والمخططات", "قاطع الدائرة والمراجعة", "سجل التدقيق والقرارات"]
)

with tab_overview:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("معدل القرارات حسب النوع")
        if decisions:
            counts = Counter(str(d.get("decision", "UNKNOWN")) for d in decisions)
            chart_df = pd.DataFrame(
                {"القرار": list(counts.keys()), "العدد": list(counts.values())}
            ).set_index("القرار")
            st.bar_chart(chart_df, horizontal=True)
        else:
            st.markdown(
                '<div class="fg-empty">لا توجد قرارات مسجّلة بعد.</div>',
                unsafe_allow_html=True,
            )

    with c2:
        st.subheader("الخسارة التراكمية (د.أ)")
        loss_val = float(Decimal(str(stats.get("loss_jod", "0"))))
        st.line_chart(pd.DataFrame({"الخسارة (د.أ)": [0.0, loss_val]}))

with tab_controls:
    left, right = st.columns(2)
    with left:
        st.subheader("قاطع الدائرة (Circuit Breaker)")
        breaker = fetch_breaker_state()
        global_frozen = bool(breaker.get("global_frozen", False))
        frozen_channels = breaker.get("frozen_channels") or {}
        hold_channels = breaker.get("hold_channels") or {}

        g_kind = "legacy" if global_frozen else "guarded"
        g_lbl = "GLOBAL_FROZEN" if global_frozen else "NORMAL"
        st.markdown(
            f'<div class="fg-channel-card"><div class="fg-channel-name">global</div>'
            f"{status_badge(g_lbl, g_kind)}</div>",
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
                f'<div class="fg-channel-card"><div class="fg-channel-name">{ch}</div>'
                f"{status_badge(lbl, kind)}</div>",
                unsafe_allow_html=True,
            )

        with st.expander("إعادة ضبط قاطع الدائرة (مشغّلَين اثنين)"):
            op1 = st.text_input("معرّف المشغّل الأول", value="op-1")
            op2 = st.text_input("معرّف المشغّل الثاني", value="op-2")
            target_ch = st.selectbox("النطاق", ["الكل (global)", "cliq", "rtgs", "swift"])
            if st.button("إرسال إعادة الضبط المزدوج", use_container_width=True):
                ch_arg = None if target_ch.startswith("الكل") else target_ch
                ok1, msg1 = reset_breaker(op1, ch_arg)
                ok2, msg2 = reset_breaker(op2, ch_arg)
                if ok1 and ok2:
                    st.success("تمت إعادة ضبط قاطع الدائرة بنجاح.")
                else:
                    st.error(f"فشل إعادة الضبط: {msg1} | {msg2}")

    with right:
        st.subheader("قائمة المراجعة البشرية (Pending HOLD)")
        queue = fetch_review_queue()
        if queue:
            for item in queue[:10]:
                rid = int(item.get("id", 0))
                rc1, rc2, rc3 = st.columns([4, 1, 1])
                reasons = ", ".join(item.get("reason_codes") or [])
                rc1.write(f"`{item.get('payment_id')}` — {reasons}")
                reviewer = st.session_state.get("reviewer_id", "rev-1")
                if rc2.button("موافقة", key=f"app-{rid}"):
                    ok, msg = submit_review_action(rid, "approve", reviewer)
                    st.success("تمت الموافقة") if ok else st.error(msg)
                if rc3.button("رفض", key=f"rej-{rid}"):
                    ok, msg = submit_review_action(rid, "reject", reviewer)
                    st.warning("تم الرفض") if ok else st.error(msg)
        else:
            st.markdown(
                '<div class="fg-empty">✓ لا توجد عمليات بانتظار المراجعة البشرية حالياً.</div>',
                unsafe_allow_html=True,
            )

with tab_audit:
    st.subheader("التحقق من سلامة سجل التدقيق المتسلسل")
    a1, a2 = st.columns([5, 2])
    a1.code(f"head_hash: {audit_info['head_hash']}")
    if a2.button("⛓ التحقق من سلامة السجل", use_container_width=True):
        ok, msg = verify_audit_chain()
        st.success(f"✓ {msg}") if ok else st.error(f"⚠ {msg}")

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
            st.markdown(
                '<div class="fg-empty">لا توجد عمليات مسجلة بعد.</div>',
                unsafe_allow_html=True,
            )
