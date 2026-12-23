"""Unified semantic design tokens, escaped HTML components, and charts for Flow Guard dashboards."""

from __future__ import annotations

import html
import math
from collections import Counter
from typing import Any

from dashboard.components.helpers import format_jod

_ALLOWED_COLORS = frozenset(
    {
        "var(--fg-text)",
        "var(--fg-muted)",
        "var(--fg-primary)",
        "var(--fg-allow)",
        "var(--fg-hold)",
        "var(--fg-block)",
        "var(--fg-freeze)",
    }
)

_SHARED_TOKENS = """
  :root {
    /* Spacing scale (4px base) */
    --sp-1: 0.25rem;
    --sp-2: 0.5rem;
    --sp-3: 0.75rem;
    --sp-4: 1rem;
    --sp-5: 1.25rem;
    --sp-6: 1.75rem;
    /* Typography scale */
    --fs-xs: 0.75rem;
    --fs-sm: 0.8125rem;
    --fs-md: 0.9375rem;
    --fs-lg: 1.25rem;
    --fs-xl: 1.375rem;
    --font-sans: system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif;
    --font-mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    /* Radii */
    --r-sm: 0.5rem;
    --r-md: 0.75rem;
    --r-pill: 999px;
  }
  .stApp {
    direction: ltr;
    text-align: left;
    font-family: var(--font-sans);
    background-color: var(--fg-bg);
    color: var(--fg-text);
  }
  .block-container {
    padding-top: 3.25rem;
    padding-bottom: var(--sp-6);
    max-width: 1320px;
  }
  a { color: var(--fg-primary); text-decoration: underline; }
  a:focus-visible, button:focus-visible, input:focus-visible, select:focus-visible {
    outline: 2px solid var(--fg-primary);
    outline-offset: 2px;
  }
  @media (prefers-reduced-motion: reduce) {
    *, *::before, *::after { transition: none !important; animation: none !important; }
  }
  .fg-kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: var(--sp-3);
    margin-bottom: var(--sp-3);
  }
  @media (max-width: 960px) {
    .fg-kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }
  @media (max-width: 480px) {
    .fg-kpi-grid { grid-template-columns: 1fr; }
  }
"""

DASHBOARD_CSS = (
    "<style>"
    + _SHARED_TOKENS
    + """
  :root {
    --fg-bg: #f8fafc;
    --fg-surface: #ffffff;
    --fg-surface-alt: #f1f5f9;
    --fg-border: #94a3b8;
    --fg-border-soft: #cbd5e1;
    --fg-text: #0f172a;
    --fg-muted: #475569;
    --fg-primary: #1d4ed8;
    --fg-primary-bg: #eff6ff;
    --fg-allow: #166534;
    --fg-allow-bg: #dcfce7;
    --fg-hold: #92400e;
    --fg-hold-bg: #fef3c7;
    --fg-block: #991b1b;
    --fg-block-bg: #fee2e2;
    --fg-freeze: #1e40af;
    --fg-freeze-bg: #dbeafe;
  }
  [data-testid="stHeader"] {
    background-color: var(--fg-bg) !important;
    color: var(--fg-text) !important;
    border-bottom: 1px solid var(--fg-border-soft);
  }
  [data-testid="stHeader"] button,
  [data-testid="stHeader"] svg {
    color: var(--fg-muted) !important;
    fill: currentColor;
  }
  .stApp a, .stMarkdown a {
    color: var(--fg-primary) !important;
    font-weight: 500;
  }
  .stApp a:hover, .stMarkdown a:hover {
    color: var(--fg-freeze) !important;
  }
  .stButton > button {
    background-color: var(--fg-surface) !important;
    color: var(--fg-text) !important;
    border: 1px solid var(--fg-border-soft) !important;
    border-radius: var(--r-sm) !important;
    font-weight: 600 !important;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05);
  }
  .stButton > button:hover {
    background-color: var(--fg-primary-bg) !important;
    color: var(--fg-primary) !important;
    border-color: var(--fg-primary) !important;
  }
  [data-testid="stTabs"] [role="tablist"] {
    border-bottom: 1px solid var(--fg-border-soft);
    gap: var(--sp-2);
  }
  [data-testid="stTabs"] button[role="tab"] {
    color: var(--fg-muted) !important;
    font-weight: 600 !important;
  }
  [data-testid="stTabs"] button[role="tab"]:hover {
    color: var(--fg-text) !important;
  }
  [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
    color: var(--fg-primary) !important;
  }
  [data-testid="stTabs"] [data-baseweb="tab-highlight"] {
    background-color: var(--fg-primary) !important;
  }
  [data-testid="stWidgetLabel"] p,
  [data-testid="stWidgetLabel"] label,
  [data-testid="stCaptionContainer"] {
    color: var(--fg-text) !important;
  }
  [data-testid="stTextInput"] input,
  [data-testid="stSelectbox"] [data-baseweb="select"] > div {
    background-color: var(--fg-surface) !important;
    color: var(--fg-text) !important;
    border-color: var(--fg-border-soft) !important;
  }
  [data-testid="stExpander"] {
    background-color: var(--fg-surface) !important;
    border: 1px solid var(--fg-border-soft) !important;
    border-radius: var(--r-sm) !important;
  }
  [data-testid="stExpander"] summary,
  [data-testid="stExpander"] summary p {
    color: var(--fg-text) !important;
    font-weight: 600 !important;
  }
  .fg-card {
    background: var(--fg-surface);
    border: 1px solid var(--fg-border-soft);
    border-radius: var(--r-md);
    padding: var(--sp-4) var(--sp-5);
    margin-bottom: var(--sp-3);
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
  }
  .fg-card-compact { margin-bottom: 0; }
  .fg-header {
    display: flex; flex-wrap: wrap; align-items: center;
    justify-content: space-between; gap: var(--sp-3);
  }
  .fg-header-title { display: flex; align-items: center; gap: var(--sp-2); flex-wrap: wrap; }
  .stMarkdown .fg-header h1, .fg-header h1 {
    font-size: var(--fs-lg) !important; font-weight: 700 !important;
    margin: 0 !important; padding: 0 !important; color: var(--fg-text) !important;
  }
  .stMarkdown h2.fg-section-h2, .fg-section-h2 {
    font-size: var(--fs-md) !important; font-weight: 700 !important;
    margin: var(--sp-2) 0 var(--sp-3) !important; padding: 0 !important; color: var(--fg-text) !important;
  }
  .fg-subtitle { font-size: var(--fs-xs); color: var(--fg-muted); margin-top: var(--sp-1); }
  .fg-badge {
    display: inline-flex; align-items: center; gap: var(--sp-1);
    padding: var(--sp-1) var(--sp-3); border-radius: var(--r-pill);
    font-size: var(--fs-xs); font-weight: 700;
  }
  .fg-badge-guarded { background: var(--fg-allow-bg); color: var(--fg-allow); border: 1px solid var(--fg-allow); }
  .fg-badge-legacy { background: var(--fg-block-bg); color: var(--fg-block); border: 1px solid var(--fg-block); }
  .fg-badge-hold { background: var(--fg-hold-bg); color: var(--fg-hold); border: 1px solid var(--fg-hold); }
  .fg-badge-freeze { background: var(--fg-freeze-bg); color: var(--fg-freeze); border: 1px solid var(--fg-freeze); }
  .fg-kpi-label { display: flex; justify-content: space-between; font-size: var(--fs-xs); color: var(--fg-muted); margin-bottom: var(--sp-1); }
  .fg-kpi-value {
    font-size: var(--fs-xl); font-weight: 700; font-family: var(--font-mono);
    font-variant-numeric: tabular-nums; color: var(--fg-text); line-height: 1.25;
    overflow-wrap: anywhere;
  }
  .fg-kpi-note { font-size: var(--fs-xs); color: var(--fg-muted); margin-top: var(--sp-1); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .fg-card-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--sp-3); gap: var(--sp-2); }
  .stMarkdown h2.fg-card-title, .fg-card-title {
    font-size: var(--fs-md) !important; font-weight: 700 !important;
    line-height: 1.35 !important; color: var(--fg-text) !important;
    margin: 0 !important; padding: 0 !important;
  }
  .fg-card-meta { font-size: var(--fs-xs); color: var(--fg-muted); font-family: var(--font-mono); white-space: nowrap; }
  .fg-bar-row { margin-bottom: var(--sp-3); }
  .fg-bar-label { display: flex; justify-content: space-between; font-size: var(--fs-sm); margin-bottom: var(--sp-1); }
  .fg-bar-name { font-weight: 600; }
  .fg-bar-track { height: 0.6rem; border-radius: var(--r-pill); background: var(--fg-surface-alt); border: 1px solid var(--fg-border-soft); overflow: hidden; }
  .fg-bar-fill { height: 100%; border-radius: var(--r-pill); }
  .fg-ch-card { background: var(--fg-surface); border: 1px solid var(--fg-border-soft); border-radius: var(--r-sm); padding: var(--sp-3); text-align: center; margin-bottom: var(--sp-2); }
  .fg-ch-name { font-size: var(--fs-sm); font-weight: 600; color: var(--fg-text); margin-bottom: var(--sp-2); }
  .fg-empty { border: 1px dashed var(--fg-border); border-radius: var(--r-sm); padding: var(--sp-6) var(--sp-4); text-align: center; color: var(--fg-muted); font-size: var(--fs-sm); background: var(--fg-surface); }
  .fg-mono-val { font-family: var(--font-mono); font-variant-numeric: tabular-nums; color: var(--fg-text); }
  .fg-note-foot { font-size: var(--fs-xs); color: var(--fg-muted); border-top: 1px solid var(--fg-border-soft); padding-top: var(--sp-2); margin-top: var(--sp-3); }
  .fg-note-foot code {
    background: var(--fg-surface-alt) !important;
    color: var(--fg-text) !important;
    border: 1px solid var(--fg-border-soft);
    padding: 0.1rem 0.35rem;
    border-radius: 0.25rem;
    font-family: var(--font-mono);
  }
  .fg-svg { width: 100%; height: auto; direction: ltr; display: block; }
  .fg-color-allow { color: var(--fg-allow); }
  .fg-color-hold { color: var(--fg-hold); }
  .fg-color-block { color: var(--fg-block); }
  .fg-color-freeze { color: var(--fg-freeze); }
</style>
"""
)

ATTACKER_CSS = (
    "<style>"
    + _SHARED_TOKENS
    + """
  :root {
    --fg-bg: #0f1218;
    --fg-surface: #181c24;
    --fg-border: #64748b;
    --fg-border-soft: #475569;
    --fg-text: #f8fafc;
    --fg-muted: #cbd5e1;
    --fg-primary: #93c5fd;
    --fg-allow: #4ade80;
    --fg-allow-bg: #14532d;
    --fg-hold: #fbbf24;
    --fg-hold-bg: #78350f;
    --fg-block: #f87171;
    --fg-block-bg: #7f1d1d;
    --fg-freeze: #93c5fd;
    --fg-freeze-bg: #1e3a8a;
  }
  .fg-card { background: var(--fg-surface); border: 1px solid var(--fg-border-soft); border-radius: var(--r-md); padding: var(--sp-4) var(--sp-5); margin-bottom: var(--sp-3); }
  .fg-card-compact { margin-bottom: 0; }
  .fg-header { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: var(--sp-3); border-inline-start: 4px solid var(--fg-block); }
  .fg-header h1 { font-size: var(--fs-lg); font-weight: 700; margin: 0; color: var(--fg-text); }
  .fg-subtitle { font-size: var(--fs-xs); color: var(--fg-muted); margin-top: var(--sp-1); }
  .fg-badge { display: inline-flex; align-items: center; gap: var(--sp-1); padding: var(--sp-1) var(--sp-3); border-radius: var(--r-pill); font-size: var(--fs-xs); font-weight: 700; font-family: var(--font-mono); }
  .fg-badge-online { background: var(--fg-block-bg); color: var(--fg-text); border: 1px solid var(--fg-block); }
  .fg-badge-offline { background: var(--fg-hold-bg); color: var(--fg-text); border: 1px solid var(--fg-hold); }
  .fg-kpi-label { display: flex; justify-content: space-between; font-size: var(--fs-xs); color: var(--fg-muted); margin-bottom: var(--sp-1); }
  .fg-kpi-value { font-size: var(--fs-xl); font-weight: 700; font-family: var(--font-mono); font-variant-numeric: tabular-nums; color: var(--fg-text); line-height: 1.25; overflow-wrap: anywhere; }
  .fg-kpi-note { font-size: var(--fs-xs); color: var(--fg-muted); margin-top: var(--sp-1); }
  .fg-table-wrap { width: 100%; overflow-x: auto; }
  .fg-feed-table { width: 100%; border-collapse: collapse; font-size: var(--fs-xs); font-family: var(--font-mono); font-variant-numeric: tabular-nums; }
  .fg-feed-table th { text-align: left; color: var(--fg-muted); padding: var(--sp-2); border-bottom: 1px solid var(--fg-border); white-space: nowrap; }
  .fg-feed-table td { padding: var(--sp-2); border-bottom: 1px solid var(--fg-border-soft); vertical-align: middle; }
  .fg-feed-table tr:last-child td { border-bottom: none; }
  .fg-pill-signed { color: var(--fg-hold); font-weight: 700; }
  .fg-pill-blocked { color: var(--fg-allow); font-weight: 700; }
  .fg-pill-hold { color: var(--fg-freeze); font-weight: 700; }
  .fg-pill-error { color: var(--fg-block); font-weight: 700; }
  .fg-empty { border: 1px dashed var(--fg-border); border-radius: var(--r-sm); padding: var(--sp-6) var(--sp-4); text-align: center; color: var(--fg-muted); font-size: var(--fs-sm); }
</style>
"""
)


def _esc(val: Any) -> str:
    return html.escape(str(val), quote=True)


def status_badge(label: str, kind: str) -> str:
    """Return an escaped pill badge combining a decorative icon and text."""
    icons = {"guarded": "●", "legacy": "▲", "hold": "⏸", "freeze": "❄"}
    safe_kind = kind if kind in icons else "hold"
    icon = icons[safe_kind]
    return (
        f'<span class="fg-badge fg-badge-{safe_kind}">'
        f'<span aria-hidden="true">{icon}</span> {_esc(label)}</span>'
    )


def kpi_strip_html(items: list[dict[str, Any]]) -> str:
    """Render the 4-column responsive KPI strip with escaped values and allowlisted colors."""
    cards: list[str] = []
    for item in items:
        color = item.get("color")
        safe_color = color if color in _ALLOWED_COLORS else None
        color_attr = f' style="color:{safe_color}"' if safe_color else ""
        icon_html = f'<span aria-hidden="true">{_esc(item.get("icon", ""))}</span>'
        note = _esc(item.get("note", ""))
        cards.append(
            f'<div class="fg-card fg-card-compact">'
            f'  <div class="fg-kpi-label"><span>{_esc(item["label"])}</span>{icon_html}</div>'
            f'  <div class="fg-kpi-value"{color_attr}>{_esc(item["value"])}</div>'
            f'  <div class="fg-kpi-note" title="{note}">{note}</div>'
            f"</div>"
        )
    return f'<div class="fg-kpi-grid">{"".join(cards)}</div>'


def loss_comparison_svg(baseline_loss: float, current_loss: float) -> str:
    """Render an honest side-by-side SVG bar comparison of Baseline vs. Current loss."""
    base = (
        baseline_loss
        if (
            isinstance(baseline_loss, (int, float))
            and math.isfinite(baseline_loss)
            and baseline_loss >= 0
        )
        else 0.0
    )
    curr = (
        current_loss
        if (
            isinstance(current_loss, (int, float))
            and math.isfinite(current_loss)
            and current_loss >= 0
        )
        else 0.0
    )
    max_val = max(base, curr, 1000.0)
    h_base = 0 if base == 0.0 else max(3, int((base / max_val) * 120))
    h_curr = 0 if curr == 0.0 else max(3, int((curr / max_val) * 120))
    y_base = 152 - h_base
    y_curr = 152 - h_curr
    curr_color = "var(--fg-block)" if curr > 0.0 else "var(--fg-allow)"
    aria = f"Baseline loss {base:,.3f} JOD versus current signer loss {curr:,.3f} JOD"
    return f"""
    <div class="fg-card">
      <div class="fg-card-head">
        <h2 class="fg-card-title">Recorded Loss: Legacy Baseline vs. Current</h2>
        <span class="fg-card-meta">JOD · cumulative comparison</span>
      </div>
      <svg class="fg-svg" viewBox="0 0 600 195" direction="ltr" role="img" aria-label="{_esc(aria)}">
        <title>{_esc(aria)}</title>
        <line x1="86" y1="32" x2="575" y2="32" stroke="var(--fg-border-soft)" stroke-dasharray="3 3" />
        <line x1="86" y1="92" x2="575" y2="92" stroke="var(--fg-border-soft)" stroke-dasharray="3 3" />
        <line x1="86" y1="152" x2="575" y2="152" stroke="var(--fg-border)" />
        <text x="78" y="36" text-anchor="end" font-size="11" fill="var(--fg-muted)">{max_val:,.0f}</text>
        <text x="78" y="96" text-anchor="end" font-size="11" fill="var(--fg-muted)">{max_val / 2:,.0f}</text>
        <text x="78" y="156" text-anchor="end" font-size="11" fill="var(--fg-muted)">0</text>
        <rect x="175" y="{y_base}" width="110" height="{h_base}" rx="6" fill="var(--fg-block)" />
        <text x="230" y="{max(18, y_base - 8)}" text-anchor="middle" font-size="12" font-weight="700" fill="var(--fg-block)">{base:,.3f} JOD</text>
        <text x="230" y="176" text-anchor="middle" font-size="12" fill="var(--fg-muted)">Legacy Baseline</text>
        <rect x="375" y="{y_curr}" width="110" height="{h_curr}" rx="6" fill="{curr_color}" />
        <text x="430" y="{max(18, y_curr - 8)}" text-anchor="middle" font-size="12" font-weight="700" fill="{curr_color}">{curr:,.3f} JOD</text>
        <text x="430" y="176" text-anchor="middle" font-size="12" fill="var(--fg-muted)">Current Signer Loss</text>
      </svg>
    </div>
    """


def decision_bars_html(decisions: list[dict[str, Any]], *, window_label: str = "last 100") -> str:
    """Render horizontal semantic progress bars for guard decisions (excluding admin rows)."""
    valid_decisions = [
        d for d in decisions if str(d.get("decision", "")) in {"ALLOW", "HOLD", "BLOCK", "FREEZE"}
    ]
    counts = Counter(str(d.get("decision")) for d in valid_decisions)
    total = max(len(valid_decisions), 1)
    specs = [
        ("BLOCK", "✕", "BLOCK", "fg-color-block", "var(--fg-block)"),
        ("ALLOW", "✓", "ALLOW", "fg-color-allow", "var(--fg-allow)"),
        ("HOLD", "⏸", "HOLD", "fg-color-hold", "var(--fg-hold)"),
        ("FREEZE", "❄", "FREEZE", "fg-color-freeze", "var(--fg-freeze)"),
    ]
    rows: list[str] = []
    for key, icon, label, cls, color in specs:
        val = counts.get(key, 0)
        pct = int((val / total) * 100) if valid_decisions else 0
        rows.append(
            f'<div class="fg-bar-row">'
            f'  <div class="fg-bar-label">'
            f'    <span class="fg-bar-name {cls}"><span aria-hidden="true">{icon}</span> {label}</span>'
            f'    <span class="fg-mono-val">{val:,}</span>'
            f"  </div>"
            f'  <div class="fg-bar-track" role="progressbar" aria-label="{label}" aria-valuenow="{pct}" aria-valuemin="0" aria-valuemax="100">'
            f'    <div class="fg-bar-fill" style="width:{pct}%;background:{color}"></div>'
            f"  </div>"
            f"</div>"
        )
    return (
        f'<div class="fg-card">'
        f'  <div class="fg-card-head">'
        f'    <h2 class="fg-card-title">Decision Breakdown ({_esc(window_label)})</h2>'
        f'    <span class="fg-card-meta">{len(valid_decisions):,} decisions</span>'
        f"  </div>"
        f"  {''.join(rows)}"
        f'  <div class="fg-note-foot">'
        f"    Anomaly models only add <code>HOLD</code> for review and never issue <code>BLOCK</code> alone."
        f"  </div>"
        f"</div>"
    )


def attack_feed_html(events: list[dict[str, Any]]) -> str:
    """Render an accessible scrollable table of adversary attack outcomes."""
    if not events:
        return (
            '<div class="fg-empty">'
            "No attack attempts launched yet. Select a target and click Launch Unauthorized Attack."
            "</div>"
        )
    shown = events[:40]
    rows: list[str] = []
    for ev in shown:
        dec = str(ev.get("decision", "ERROR"))
        if dec == "SIGNED":
            cls, icon = "fg-pill-signed", "▲"
        elif dec == "HOLD":
            cls, icon = "fg-pill-hold", "⏸"
        elif dec in {"BLOCK", "FREEZE", "REJECTED"}:
            cls, icon = "fg-pill-blocked", "🛡"
        else:
            cls, icon = "fg-pill-error", "✕"
        reason_esc = _esc(ev.get("reason", "—"))
        amt_str = format_jod(ev.get("amount_jod", "0"))
        rows.append(
            f"<tr>"
            f"<td>{_esc(ev.get('ts', ''))}</td>"
            f"<td>{_esc(ev.get('target', ''))}</td>"
            f"<td>{_esc(str(ev.get('channel', '')).upper())}</td>"
            f"<td>{_esc(amt_str)}</td>"
            f'<td class="{cls}"><span aria-hidden="true">{icon}</span> {_esc(dec)}</td>'
            f'<td title="{reason_esc}">{reason_esc}</td>'
            f"</tr>"
        )
    trunc_note = (
        f'<div class="fg-kpi-note">Showing latest {len(shown)} of {len(events)} attempts.</div>'
        if len(events) > 40
        else ""
    )
    return (
        '<div class="fg-card">'
        '  <div class="fg-table-wrap">'
        '    <table class="fg-feed-table">'
        "      <thead><tr>"
        '        <th scope="col">Time (UTC)</th><th scope="col">Target</th>'
        '        <th scope="col">Channel</th><th scope="col">Amount</th>'
        '        <th scope="col">Result</th><th scope="col">Detail</th>'
        "      </tr></thead>"
        f"      <tbody>{''.join(rows)}</tbody>"
        "    </table>"
        "  </div>"
        f"  {trunc_note}"
        "</div>"
    )
