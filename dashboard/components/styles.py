"""Design tokens and accessible Arabic RTL stylesheet for the Streamlit dashboard."""

from __future__ import annotations

DASHBOARD_CSS = """
<style>
  :root {
    --fg-bg: #f8fafc;
    --fg-surface: #ffffff;
    --fg-border: #e2e8f0;
    --fg-text: #0f172a;
    --fg-muted: #475569;
    --fg-allow: #15803d;
    --fg-allow-bg: #dcfce7;
    --fg-hold: #b45309;
    --fg-hold-bg: #fef3c7;
    --fg-block: #b91c1c;
    --fg-block-bg: #fee2e2;
  }

  html, body, [class*="css"], .stApp {
    direction: rtl;
    text-align: right;
    font-family: "Segoe UI", Tahoma, Arial, sans-serif;
  }

  .block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
    max-width: 1320px;
  }

  .fg-header {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
    padding: 1rem 1.25rem;
    border: 1px solid var(--fg-border);
    border-radius: 0.75rem;
    background: rgba(255, 255, 255, 0.04);
    margin-bottom: 1rem;
  }

  .fg-header h1 {
    font-size: 1.35rem;
    font-weight: 700;
    margin: 0;
    line-height: 1.3;
  }

  .fg-subtitle {
    font-size: 0.82rem;
    opacity: 0.75;
    margin-top: 0.25rem;
  }

  .fg-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    padding: 0.35rem 0.85rem;
    border-radius: 999px;
    font-size: 0.85rem;
    font-weight: 700;
  }

  .fg-badge-guarded {
    background: var(--fg-allow-bg);
    color: var(--fg-allow);
    border: 1px solid rgba(21, 128, 61, 0.25);
  }

  .fg-badge-legacy {
    background: var(--fg-block-bg);
    color: var(--fg-block);
    border: 1px solid rgba(185, 28, 28, 0.25);
  }

  .fg-badge-hold {
    background: var(--fg-hold-bg);
    color: var(--fg-hold);
    border: 1px solid rgba(180, 83, 9, 0.25);
  }

  .fg-channel-card {
    padding: 0.85rem 1rem;
    border: 1px solid var(--fg-border);
    border-radius: 0.65rem;
    margin-bottom: 0.5rem;
  }

  .fg-channel-name {
    font-size: 0.8rem;
    opacity: 0.75;
    margin-bottom: 0.35rem;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  }

  .fg-empty {
    border: 1px dashed var(--fg-border);
    border-radius: 0.65rem;
    padding: 1.5rem;
    text-align: center;
    opacity: 0.85;
  }

  [data-testid="stMetric"] {
    border: 1px solid var(--fg-border);
    border-radius: 0.75rem;
    padding: 0.9rem 1rem;
  }

  [data-testid="stMetricValue"] {
    font-variant-numeric: tabular-nums;
    font-size: 1.45rem;
  }
</style>
"""


def status_badge(label: str, kind: str) -> str:
    """Return an accessible pill combining a symbol icon with text."""
    icons = {"guarded": "●", "legacy": "▲", "hold": "⏸"}
    icon = icons.get(kind, "●")
    cls = f"fg-badge fg-badge-{kind}"
    return f'<span class="{cls}" role="status">{icon} {label}</span>'
