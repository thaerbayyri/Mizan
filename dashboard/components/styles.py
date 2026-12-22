"""Design tokens, SVG charts, and accessible English LTR components for Flow Guard dashboard."""

from __future__ import annotations

from collections import Counter
from typing import Any

DASHBOARD_CSS = """
<style>
  :root {
    --fg-bg: #f8fafc;
    --fg-surface: #ffffff;
    --fg-border: #e2e8f0;
    --fg-text: #0f172a;
    --fg-muted: #64748b;
    --fg-primary: #2563eb;
    --fg-allow: #15803d;
    --fg-allow-bg: #dcfce7;
    --fg-hold: #b45309;
    --fg-hold-bg: #fef3c7;
    --fg-block: #b91c1c;
    --fg-block-bg: #fee2e2;
    --fg-freeze: #1d4ed8;
    --fg-freeze-bg: #dbeafe;
  }

  @media (prefers-color-scheme: dark) {
    :root {
      --fg-bg: #0f172a;
      --fg-surface: #1e293b;
      --fg-border: #334155;
      --fg-text: #f8fafc;
      --fg-muted: #94a3b8;
      --fg-primary: #60a5fa;
      --fg-allow: #4ade80;
      --fg-allow-bg: rgba(22, 163, 74, 0.16);
      --fg-hold: #fbbf24;
      --fg-hold-bg: rgba(217, 119, 6, 0.16);
      --fg-block: #f87171;
      --fg-block-bg: rgba(220, 38, 38, 0.16);
      --fg-freeze: #60a5fa;
      --fg-freeze-bg: rgba(37, 99, 235, 0.16);
    }
  }

  html, body, [class*="css"], .stApp {
    direction: ltr;
    text-align: left;
    font-family: "Segoe UI", Tahoma, Arial, sans-serif;
  }

  .block-container {
    padding-top: 1.25rem;
    padding-bottom: 2rem;
    max-width: 1320px;
  }

  .fg-card {
    background: var(--fg-surface);
    border: 1px solid var(--fg-border);
    border-radius: 0.75rem;
    padding: 1rem 1.15rem;
    margin-bottom: 0.75rem;
  }

  .fg-header {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
  }

  .fg-header-title {
    display: flex;
    align-items: center;
    gap: 0.6rem;
    flex-wrap: wrap;
  }

  .fg-header h1 {
    font-size: 1.25rem;
    font-weight: 700;
    margin: 0;
    color: var(--fg-text);
  }

  .fg-subtitle {
    font-size: 0.78rem;
    color: var(--fg-muted);
    margin-top: 0.25rem;
  }

  .fg-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.22rem 0.7rem;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 700;
  }

  .fg-badge-guarded {
    background: var(--fg-allow-bg);
    color: var(--fg-allow);
    border: 1px solid rgba(21, 128, 61, 0.28);
  }

  .fg-badge-legacy {
    background: var(--fg-block-bg);
    color: var(--fg-block);
    border: 1px solid rgba(185, 28, 28, 0.28);
  }

  .fg-badge-hold {
    background: var(--fg-hold-bg);
    color: var(--fg-hold);
    border: 1px solid rgba(180, 83, 9, 0.28);
  }

  .fg-kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 0.75rem;
    margin-bottom: 0.75rem;
  }

  @media (max-width: 900px) {
    .fg-kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }

  .fg-kpi-label {
    display: flex;
    justify-content: space-between;
    font-size: 0.76rem;
    color: var(--fg-muted);
    margin-bottom: 0.3rem;
  }

  .fg-kpi-value {
    font-size: 1.4rem;
    font-weight: 700;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-variant-numeric: tabular-nums;
    color: var(--fg-text);
    line-height: 1.25;
  }

  .fg-kpi-note {
    font-size: 0.74rem;
    color: var(--fg-muted);
    margin-top: 0.25rem;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .fg-card-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.75rem;
  }

  .fg-card-title {
    font-size: 0.92rem;
    font-weight: 700;
    color: var(--fg-text);
  }

  .fg-card-meta {
    font-size: 0.74rem;
    color: var(--fg-muted);
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  }

  .fg-bar-row { margin-bottom: 0.7rem; }
  .fg-bar-label {
    display: flex;
    justify-content: space-between;
    font-size: 0.78rem;
    margin-bottom: 0.25rem;
  }
  .fg-bar-track {
    height: 0.6rem;
    border-radius: 999px;
    background: var(--fg-border);
    overflow: hidden;
  }
  .fg-bar-fill {
    height: 100%;
    border-radius: 999px;
  }

  .fg-ch-card {
    background: var(--fg-surface);
    border: 1px solid var(--fg-border);
    border-radius: 0.65rem;
    padding: 0.85rem;
    text-align: center;
  }
  .fg-ch-name {
    font-size: 0.78rem;
    color: var(--fg-muted);
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    margin-bottom: 0.4rem;
  }

  .fg-empty {
    border: 1px dashed var(--fg-border);
    border-radius: 0.65rem;
    padding: 1.75rem 1rem;
    text-align: center;
    color: var(--fg-muted);
    font-size: 0.85rem;
  }

  .fg-mono-val {
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  }

  .fg-note-foot {
    font-size: 0.74rem;
    color: var(--fg-muted);
    border-top: 1px solid var(--fg-border);
    padding-top: 0.6rem;
    margin-top: 0.75rem;
  }
</style>
"""


def status_badge(label: str, kind: str) -> str:
    """Return an accessible pill badge combining an icon symbol and text."""
    icons = {"guarded": "●", "legacy": "▲", "hold": "⏸"}
    icon = icons.get(kind, "●")
    return f'<span class="fg-badge fg-badge-{kind}" role="status">{icon} {label}</span>'


def kpi_strip_html(items: list[dict[str, Any]]) -> str:
    """Render the 4-column responsive KPI strip matching the redesigned mockup."""
    cards: list[str] = []
    for item in items:
        color_style = f' style="color:{item["color"]}"' if item.get("color") else ""
        cards.append(
            f'<div class="fg-card" style="margin-bottom:0">'
            f'  <div class="fg-kpi-label"><span>{item["label"]}</span><span>{item["icon"]}</span></div>'
            f'  <div class="fg-kpi-value"{color_style}>{item["value"]}</div>'
            f'  <div class="fg-kpi-note">{item["note"]}</div>'
            f"</div>"
        )
    return f'<div class="fg-kpi-grid">{"".join(cards)}</div>'


def loss_comparison_svg(legacy_loss: float, guarded_loss: float) -> str:
    """Render a clean SVG comparing cumulative loss in Legacy vs Guarded mode."""
    max_val = max(legacy_loss, guarded_loss, 1000.0)
    y_legacy = 164 - int((legacy_loss / max_val) * 140)
    y_guarded = 164 - int((guarded_loss / max_val) * 140)
    mid_label = f"{max_val / 2:,.0f}"
    top_label = f"{max_val:,.0f}"
    return f"""
    <div class="fg-card">
      <div class="fg-card-head">
        <span class="fg-card-title">Cumulative Loss vs. Legacy (Unguarded) Mode</span>
        <span class="fg-card-meta">JOD · live</span>
      </div>
      <svg viewBox="0 0 560 190" direction="ltr" style="width:100%;height:auto;direction:ltr" role="img" aria-label="Cumulative loss comparison chart">
        <line x1="56" y1="24" x2="540" y2="24" stroke="var(--fg-border)" stroke-dasharray="3 3" />
        <line x1="56" y1="94" x2="540" y2="94" stroke="var(--fg-border)" stroke-dasharray="3 3" />
        <line x1="56" y1="164" x2="540" y2="164" stroke="var(--fg-border)" />
        <text x="48" y="28" text-anchor="end" font-size="11" fill="var(--fg-muted)">{top_label}</text>
        <text x="48" y="98" text-anchor="end" font-size="11" fill="var(--fg-muted)">{mid_label}</text>
        <text x="48" y="168" text-anchor="end" font-size="11" fill="var(--fg-muted)">0</text>
        <polyline fill="none" stroke="var(--fg-block)" stroke-width="2.5" stroke-dasharray="6 4"
          points="56,164 160,{int(164 - (164 - y_legacy) * 0.28)} 280,{int(164 - (164 - y_legacy) * 0.56)} 410,{int(164 - (164 - y_legacy) * 0.80)} 540,{y_legacy}" />
        <polyline fill="none" stroke="var(--fg-allow)" stroke-width="3"
          points="56,164 540,{y_guarded}" />
        <circle cx="540" cy="{y_legacy}" r="4" fill="var(--fg-block)" />
        <circle cx="540" cy="{y_guarded}" r="4" fill="var(--fg-allow)" />
      </svg>
      <div style="display:flex;gap:1.25rem;flex-wrap:wrap;font-size:0.78rem;padding-top:0.4rem">
        <span style="color:var(--fg-block);font-weight:600">-- Legacy / Unguarded ({legacy_loss:,.0f} JOD)</span>
        <span style="color:var(--fg-allow);font-weight:600">— Guarded ({guarded_loss:,.3f} JOD)</span>
      </div>
    </div>
    """


def decision_bars_html(decisions: list[dict[str, Any]]) -> str:
    """Render horizontal semantic progress bars for decision counts."""
    counts = Counter(str(d.get("decision", "UNKNOWN")) for d in decisions)
    total = max(sum(counts.values()), 1)
    specs = [
        ("BLOCK", "✕ BLOCK", "var(--fg-block)"),
        ("ALLOW", "✓ ALLOW", "var(--fg-allow)"),
        ("HOLD", "⏸ HOLD", "var(--fg-hold)"),
        ("FREEZE", "❄ FREEZE", "var(--fg-freeze)"),
    ]
    rows: list[str] = []
    for key, label, color in specs:
        val = counts.get(key, 0)
        pct = int((val / total) * 100) if decisions else 0
        rows.append(
            f'<div class="fg-bar-row">'
            f'  <div class="fg-bar-label">'
            f'    <span style="font-weight:600;color:{color}">{label}</span>'
            f'    <span class="fg-mono-val">{val:,}</span>'
            f"  </div>"
            f'  <div class="fg-bar-track">'
            f'    <div class="fg-bar-fill" style="width:{pct}%;background:{color}"></div>'
            f"  </div>"
            f"</div>"
        )
    return (
        f'<div class="fg-card">'
        f'  <div class="fg-card-head">'
        f'    <span class="fg-card-title">Decision Breakdown by Type</span>'
        f'    <span class="fg-card-meta">{len(decisions):,} decisions</span>'
        f"  </div>"
        f"  {''.join(rows)}"
        f'  <div class="fg-note-foot">'
        f"    The AI model can only add <code>HOLD</code> and never issues <code>BLOCK</code> on its own."
        f"  </div>"
        f"</div>"
    )


ATTACKER_CSS = """
<style>
  :root {
    --atk-bg: #111318;
    --atk-surface: #181b22;
    --atk-border: #2a2f3a;
    --atk-text: #f1f5f9;
    --atk-muted: #94a3b8;
    --atk-red: #f87171;
    --atk-red-bg: rgba(239, 68, 68, 0.14);
    --atk-amber: #fbbf24;
    --atk-amber-bg: rgba(245, 158, 11, 0.14);
    --atk-green: #4ade80;
    --atk-green-bg: rgba(34, 197, 94, 0.14);
  }

  html, body, [class*="css"], .stApp {
    direction: ltr;
    text-align: left;
    background-color: var(--atk-bg);
    color: var(--atk-text);
    font-family: "Segoe UI", Tahoma, Arial, sans-serif;
  }

  .block-container {
    padding-top: 1.25rem;
    padding-bottom: 2rem;
    max-width: 1320px;
  }

  .atk-card {
    background: var(--atk-surface);
    border: 1px solid var(--atk-border);
    border-radius: 0.75rem;
    padding: 1rem 1.15rem;
    margin-bottom: 0.75rem;
  }

  .atk-header {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
    border-left: 4px solid #dc2626;
  }

  .atk-header h1 {
    font-size: 1.25rem;
    font-weight: 700;
    margin: 0;
    color: var(--atk-text);
  }

  .atk-subtitle {
    font-size: 0.78rem;
    color: var(--atk-muted);
    margin-top: 0.25rem;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  }

  .atk-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.22rem 0.7rem;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 700;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  }

  .atk-badge-online {
    background: var(--atk-red-bg);
    color: var(--atk-red);
    border: 1px solid rgba(248, 113, 113, 0.35);
  }

  .atk-badge-offline {
    background: var(--atk-amber-bg);
    color: var(--atk-amber);
    border: 1px solid rgba(251, 191, 36, 0.35);
  }

  .atk-kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 0.75rem;
    margin-bottom: 0.75rem;
  }

  @media (max-width: 900px) {
    .atk-kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }

  .atk-feed-row {
    display: grid;
    grid-template-columns: 95px 80px 75px 115px 95px 1fr;
    gap: 0.5rem;
    align-items: center;
    padding: 0.5rem 0.75rem;
    border-bottom: 1px solid var(--atk-border);
    font-size: 0.78rem;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  }

  .atk-feed-row:last-child { border-bottom: none; }
  .atk-pill-signed { color: var(--atk-amber); font-weight: 700; }
  .atk-pill-blocked { color: var(--atk-green); font-weight: 700; }
  .atk-pill-error { color: var(--atk-red); font-weight: 700; }
</style>
"""


def attack_feed_html(events: list[dict[str, Any]]) -> str:
    """Render compact monospace rows showing adversary attack outcomes."""
    if not events:
        return (
            '<div class="atk-card" style="text-align:center;color:var(--atk-muted);padding:2rem">'
            "No attack attempts launched yet. Select a target and click Launch Unauthorized Attack."
            "</div>"
        )
    header = (
        '<div class="atk-feed-row" style="color:var(--atk-muted);font-weight:700">'
        "<span>TIME</span><span>TARGET</span><span>CHANNEL</span>"
        "<span>AMOUNT</span><span>RESULT</span><span>REASON / DETAIL</span>"
        "</div>"
    )
    rows: list[str] = []
    for ev in events[:40]:
        dec = str(ev.get("decision", "ERROR"))
        if dec == "SIGNED":
            cls, icon = "atk-pill-signed", "▲"
        elif dec in {"BLOCK", "HOLD", "FREEZE", "REJECTED"}:
            cls, icon = "atk-pill-blocked", "🛡"
        else:
            cls, icon = "atk-pill-error", "✕"
        rows.append(
            f'<div class="atk-feed-row">'
            f'<span style="color:var(--atk-muted)">{ev.get("ts", "")}</span>'
            f"<span>{ev.get('target', '')}</span>"
            f"<span>{ev.get('channel', '')}</span>"
            f"<span>{ev.get('amount_jod', '0')} JOD</span>"
            f'<span class="{cls}">{icon} {dec}</span>'
            f'<span style="color:var(--atk-text);overflow:hidden;text-overflow:ellipsis;white-space:nowrap">{ev.get("reason", "—")}</span>'
            f"</div>"
        )
    return f'<div class="atk-card" style="padding:0.25rem 0.5rem">{header}{"".join(rows)}</div>'
