"""Render basic simulation sanity charts using Pillow (no matplotlib needed). Owner: AI-1.

Outputs:
    docs/figures/hourly_volume.png
    docs/figures/amount_by_channel.png
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parents[1]


def _draw_bar_chart(
    title: str,
    labels: list[str],
    values: list[float],
    out_path: Path,
    *,
    bar_color: tuple[int, int, int] = (34, 116, 165),
    unit: str = "",
) -> None:
    width, height = 1000, 520
    margin_l, margin_r, margin_t, margin_b = 70, 40, 60, 70
    img = Image.new("RGB", (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    draw.text((margin_l, 22), title, fill=(20, 20, 20))
    plot_w = width - margin_l - margin_r
    plot_h = height - margin_t - margin_b
    y0 = margin_t + plot_h

    # Axes
    draw.line(
        [(margin_l, margin_t), (margin_l, y0), (width - margin_r, y0)], fill=(80, 80, 80), width=2
    )

    max_val = max(values) if values and max(values) > 0 else 1.0
    n = max(len(values), 1)
    step = plot_w / n
    bar_w = max(4, int(step * 0.72))

    # Y-axis max label
    draw.text((8, margin_t - 6), f"{max_val:,.0f}{unit}", fill=(90, 90, 90))
    draw.text((8, y0 - 10), "0", fill=(90, 90, 90))

    for i, (label, val) in enumerate(zip(labels, values, strict=False)):
        cx = margin_l + int(i * step + step / 2)
        bar_h = int((val / max_val) * (plot_h - 10))
        left = cx - bar_w // 2
        right = cx + bar_w // 2
        top = y0 - bar_h
        if bar_h > 0:
            draw.rectangle([left, top, right, y0 - 1], fill=bar_color)
        draw.text((left, y0 + 8), label, fill=(40, 40, 40))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)


def generate_plots(sim_dir: Path, fig_dir: Path) -> None:
    files = sorted(sim_dir.glob("day_*.parquet"))
    if not files:
        raise FileNotFoundError(f"No day_*.parquet files found in {sim_dir}")

    hourly_counts = np.zeros(24, dtype=np.int64)
    channel_amounts: dict[str, list[float]] = {"cliq": [], "rtgs": [], "swift": [], "payroll": []}

    for path in files:
        table = pq.read_table(path, columns=["type", "channel", "amount_jod", "ts"])
        df = table.to_pandas()
        created = df[df["type"] == "CREATED"]
        hours = created["ts"].dt.tz_convert("Asia/Amman").dt.hour
        vc = hours.value_counts()
        for h, cnt in vc.items():
            hourly_counts[int(h)] += int(cnt)
        for ch, group in created.groupby("channel"):
            key = str(ch)
            if key in channel_amounts:
                channel_amounts[key].extend(group["amount_jod"].astype(float).tolist())

    _draw_bar_chart(
        "Hourly Payment Volume (Asia/Amman, all simulated days)",
        [f"{h:02d}" for h in range(24)],
        [float(x) for x in hourly_counts],
        fig_dir / "hourly_volume.png",
        bar_color=(34, 116, 165),
    )

    ch_labels = [k.upper() for k in ("cliq", "rtgs", "swift", "payroll")]
    ch_medians = [
        float(np.median(channel_amounts[k])) if channel_amounts[k] else 0.0
        for k in ("cliq", "rtgs", "swift", "payroll")
    ]
    _draw_bar_chart(
        "Median Payment Amount by Channel (JOD)",
        ch_labels,
        ch_medians,
        fig_dir / "amount_by_channel.png",
        bar_color=(46, 139, 87),
        unit="",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate simulation sanity plots.")
    parser.add_argument("--sim-dir", type=Path, default=REPO_ROOT / "data" / "sim")
    parser.add_argument("--out-dir", type=Path, default=REPO_ROOT / "docs" / "figures")
    args = parser.parse_args()

    generate_plots(args.sim_dir, args.out_dir)
    print(f"Wrote charts to {args.out_dir}")


if __name__ == "__main__":
    main()
