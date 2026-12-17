#!/usr/bin/env python3
"""Membuat diagram rangkaian HD (PNG 250 DPI & SVG) untuk Node ESP32 Ruang Server."""

from __future__ import annotations

from pathlib import Path

import matplotlib.patches as patches
import matplotlib.pyplot as plt


def add_junction(ax: plt.Axes, x: float, y: float, color: str = "#1E293B") -> None:
    ax.plot(x, y, marker="o", markersize=5.5, color=color, zorder=6)


def add_ground_symbol(ax: plt.Axes, x: float, y: float, color: str = "#1E293B") -> None:
    ax.plot([x, x], [y, y - 1.2], color=color, lw=2.0, zorder=4)
    ax.plot([x - 1.4, x + 1.4], [y - 1.2, y - 1.2], color=color, lw=2.2, zorder=4)
    ax.plot([x - 0.9, x + 0.9], [y - 1.9, y - 1.9], color=color, lw=2.0, zorder=4)
    ax.plot([x - 0.4, x + 0.4], [y - 2.6, y - 2.6], color=color, lw=1.8, zorder=4)


def draw_resistor(ax: plt.Axes, x0: float, x1: float, y: float, label: str) -> None:
    mid = (x0 + x1) / 2.0
    body_w = 5.0
    body_h = 1.9
    ax.plot([x0, mid - body_w / 2.0], [y, y], color="#EA580C", lw=2.4, zorder=3)
    ax.plot([mid + body_w / 2.0, x1], [y, y], color="#EA580C", lw=2.4, zorder=3)
    body = patches.FancyBboxPatch(
        (mid - body_w / 2.0, y - body_h / 2.0),
        body_w,
        body_h,
        boxstyle="round,pad=0.1,rounding_size=0.35",
        facecolor="#FDE68A",
        edgecolor="#92400E",
        linewidth=1.5,
        zorder=5,
    )
    ax.add_patch(body)
    for dx, band_col in [(-1.5, "#DC2626"), (-0.5, "#DC2626"), (0.5, "#78350F"), (1.5, "#D97706")]:
        ax.plot([mid + dx, mid + dx], [y - body_h / 2.0 + 0.1, y + body_h / 2.0 - 0.1], color=band_col, lw=2.0, zorder=6)
    ax.text(mid, y + 1.8, label, ha="center", va="bottom", fontsize=9.0, fontweight="bold", color="#78350F")


def build_diagram(out_dir: Path) -> tuple[Path, Path]:
    fig, ax = plt.subplots(figsize=(13.6, 7.4), dpi=250)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 58)
    ax.axis("off")

    # Outer border frame
    frame = patches.FancyBboxPatch(
        (1.0, 1.0), 98.0, 56.0,
        boxstyle="round,pad=0.2,rounding_size=1.2",
        facecolor="#F8FAFC",
        edgecolor="#CBD5E1",
        linewidth=1.4,
        zorder=0,
    )
    ax.add_patch(frame)

    # Header
    ax.text(
        50, 54.4,
        "Gambar 1. Rangkaian Node Telemetri Ruang Server — ESP32 DevKit (SERVER01)",
        ha="center", va="center", fontsize=14.2, fontweight="bold", color="#0F172A",
    )

    # Evenly spaced color legend pills (zero overlap)
    legend_items = [
        (11.0, "#DC2626", "3V3 (Catu 3,3 V)"),
        (30.5, "#2563EB", "GPIO34 (ADC1 Suhu)"),
        (52.0, "#0891B2", "GPIO27 (Pintu)"),
        (70.5, "#EA580C", "GPIO25 (LED)"),
        (88.0, "#1E293B", "Common GND"),
    ]
    for lx, col, txt in legend_items:
        ax.plot([lx - 7.0, lx - 4.8], [51.0, 51.0], color=col, lw=3.2, solid_capstyle="round")
        ax.text(lx - 4.2, 51.0, txt, ha="left", va="center", fontsize=8.5, color="#334155", fontweight="bold")

    # ==========================================================
    # CENTER: ESP32 DevKit Board (x=36.5..61.5, y=11.8..46.8)
    # ==========================================================
    bx, by, bw, bh = 36.5, 11.8, 25.0, 35.0
    board = patches.FancyBboxPatch(
        (bx, by), bw, bh,
        boxstyle="round,pad=0.2,rounding_size=1.4",
        facecolor="#0B4F3A",
        edgecolor="#063B2B",
        linewidth=2.2,
        zorder=2,
    )
    ax.add_patch(board)

    # RF Shield (narrower at top so GPIO27/3V3 labels never touch it)
    shield = patches.FancyBboxPatch(
        (bx + 7.2, by + 26.8), 10.6, 6.8,
        boxstyle="round,pad=0.1,rounding_size=0.5",
        facecolor="#CBD5E1",
        edgecolor="#64748B",
        linewidth=1.3,
        zorder=3,
    )
    ax.add_patch(shield)
    ax.text(bx + bw / 2.0, by + 30.2, "ESP-WROOM-32\nWi-Fi 2.4 GHz", ha="center", va="center",
            fontsize=7.8, fontweight="bold", color="#1E293B", zorder=4)

    # Micro-USB port at bottom
    usb = patches.FancyBboxPatch(
        (bx + 9.0, by - 1.2), 7.0, 2.4,
        boxstyle="round,pad=0.05,rounding_size=0.3",
        facecolor="#94A3B8",
        edgecolor="#475569",
        linewidth=1.3,
        zorder=3,
    )
    ax.add_patch(usb)

    # Center labels placed in pin-free vertical bands
    ax.text(bx + bw / 2.0, 32.0, "ESP32 DevKit", ha="center", va="center",
            fontsize=14.2, fontweight="bold", color="#FFFFFF", zorder=4)
    ax.text(bx + bw / 2.0, 22.8, "Node ID: SERVER01\nLogika I/O: 3,3 V Only", ha="center", va="center",
            fontsize=8.8, color="#A7F3D0", zorder=4)
    ax.text(bx + bw / 2.0, 14.0, "Micro-USB (UART / Power)", ha="center", va="center",
            fontsize=7.6, color="#D1FAE5", zorder=4)

    # Left pins of ESP32 (y = 37.5, 28.0, 18.5)
    left_pins = [
        (37.5, "3V3", "#DC2626"),
        (28.0, "GPIO34", "#2563EB"),
        (18.5, "GND", "#1E293B"),
    ]
    for py, pname, pcol in left_pins:
        pad = patches.Circle((bx + 1.1, py), radius=0.62, facecolor="#F8FAFC", edgecolor=pcol, lw=1.8, zorder=5)
        ax.add_patch(pad)
        ax.text(bx + 2.3, py, pname, ha="left", va="center", fontsize=9.5, fontweight="bold", color="#FFFFFF", zorder=5)

    # Right pins of ESP32 (y = 37.5, 27.0, 17.0)
    right_pins = [
        (37.5, "GPIO27", "#0891B2"),
        (27.0, "GPIO25", "#EA580C"),
        (17.0, "GND", "#1E293B"),
    ]
    for py, pname, pcol in right_pins:
        pad = patches.Circle((bx + bw - 1.1, py), radius=0.62, facecolor="#F8FAFC", edgecolor=pcol, lw=1.8, zorder=5)
        ax.add_patch(pad)
        ax.text(bx + bw - 2.3, py, pname, ha="right", va="center", fontsize=9.5, fontweight="bold", color="#FFFFFF", zorder=5)

    # ==========================================================
    # LEFT SIDE: Potentiometer 10 kOhm (x=3.0..24.5, y=15.0..46.8)
    # ==========================================================
    pot_card = patches.FancyBboxPatch(
        (3.0, 15.0), 21.5, 31.8,
        boxstyle="round,pad=0.2,rounding_size=1.0",
        facecolor="#FFFFFF",
        edgecolor="#CBD5E1",
        linewidth=1.3,
        zorder=1,
    )
    ax.add_patch(pot_card)
    ax.text(13.75, 44.3, "Potensiometer 10 k\u03a9", ha="center", va="center",
            fontsize=11.0, fontweight="bold", color="#0F172A", zorder=3)
    ax.text(13.75, 41.7, "(Simulasi Suhu 15\u201345 \u00b0C)", ha="center", va="center",
            fontsize=8.6, color="#475569", zorder=3)

    # Potentiometer body shifted left so terminal labels sit cleanly to its right
    pot_outer = patches.Circle((8.2, 28.0), radius=4.1, facecolor="#E2E8F0", edgecolor="#475569", lw=1.8, zorder=3)
    ax.add_patch(pot_outer)
    pot_inner = patches.Circle((8.2, 28.0), radius=2.5, facecolor="#94A3B8", edgecolor="#334155", lw=1.4, zorder=4)
    ax.add_patch(pot_inner)
    knob = patches.Rectangle((7.8, 28.0), 0.8, 2.3, facecolor="#1E293B", zorder=5)
    ax.add_patch(knob)

    # Orthogonal routes from pot to right edge of pot_card (x = 23.0)
    # Kaki 1 (3V3) -> y=37.5
    ax.plot([11.1, 13.8, 13.8, 23.0], [31.0, 31.0, 37.5, 37.5], color="#DC2626", lw=2.2, zorder=3)
    add_junction(ax, 23.0, 37.5, "#DC2626")
    ax.text(22.3, 38.4, "Kaki 1 (3V3)", ha="right", va="bottom", fontsize=8.2, fontweight="bold", color="#DC2626", zorder=4)

    # Wiper (ADC1) -> y=28.0
    ax.plot([12.3, 23.0], [28.0, 28.0], color="#2563EB", lw=2.2, zorder=3)
    add_junction(ax, 23.0, 28.0, "#2563EB")
    ax.text(22.3, 28.9, "Wiper (ADC1)", ha="right", va="bottom", fontsize=8.2, fontweight="bold", color="#2563EB", zorder=4)

    # Kaki 2 (GND) -> y=18.5
    ax.plot([11.1, 13.8, 13.8, 23.0], [25.0, 25.0, 18.5, 18.5], color="#1E293B", lw=2.2, zorder=3)
    add_junction(ax, 23.0, 18.5, "#1E293B")
    ax.text(22.3, 19.4, "Kaki 2 (GND)", ha="right", va="bottom", fontsize=8.2, fontweight="bold", color="#1E293B", zorder=4)

    # Horizontal wires: Potentiometer <-> ESP32 Left Pins
    ax.plot([23.0, bx + 0.48], [37.5, 37.5], color="#DC2626", lw=2.6, zorder=4)
    ax.text(30.5, 38.6, "3,3 V\n(Jangan 5V)", ha="center", va="bottom", fontsize=8.4, fontweight="bold", color="#DC2626")

    ax.plot([23.0, bx + 0.48], [28.0, 28.0], color="#2563EB", lw=2.6, zorder=4)
    ax.text(30.5, 29.1, "wiper \u2192 ADC1", ha="center", va="bottom", fontsize=8.4, fontweight="bold", color="#2563EB")

    ax.plot([23.0, bx + 0.48], [18.5, 18.5], color="#1E293B", lw=2.6, zorder=4)
    add_junction(ax, 29.5, 18.5, "#1E293B")
    add_ground_symbol(ax, 29.5, 18.5, "#1E293B")
    ax.text(33.2, 19.5, "GND", ha="center", va="bottom", fontsize=8.4, fontweight="bold", color="#1E293B")

    # ==========================================================
    # RIGHT SIDE TOP: Push Button (x=72.0..97.0, y=34.0..46.8)
    # ==========================================================
    btn_card = patches.FancyBboxPatch(
        (72.0, 34.0), 25.0, 12.8,
        boxstyle="round,pad=0.2,rounding_size=1.0",
        facecolor="#FFFFFF",
        edgecolor="#CBD5E1",
        linewidth=1.3,
        zorder=1,
    )
    ax.add_patch(btn_card)
    ax.text(84.5, 44.5, "Push Button (Simulasi Pintu)", ha="center", va="center",
            fontsize=10.4, fontweight="bold", color="#0F172A", zorder=3)

    btn_body = patches.FancyBboxPatch(
        (78.5, 35.4), 8.2, 5.0,
        boxstyle="round,pad=0.1,rounding_size=0.5",
        facecolor="#E2E8F0",
        edgecolor="#475569",
        linewidth=1.6,
        zorder=3,
    )
    ax.add_patch(btn_body)
    btn_cap = patches.Circle((82.6, 37.9), radius=1.6, facecolor="#334155", edgecolor="#0F172A", lw=1.2, zorder=4)
    ax.add_patch(btn_cap)
    ax.text(77.7, 38.6, "Kaki 1", ha="right", va="bottom", fontsize=8.2, fontweight="bold", color="#0891B2")
    ax.text(87.5, 38.6, "Kaki 2", ha="left", va="bottom", fontsize=8.2, fontweight="bold", color="#1E293B")

    # Wire GPIO27 (y=37.5) -> Push Button Kaki 1
    ax.plot([bx + bw - 0.48, 78.5], [37.5, 37.5], color="#0891B2", lw=2.6, zorder=4)
    ax.text(66.7, 38.6, "INPUT_PULLUP\n(Aktif LOW)", ha="center", va="bottom", fontsize=8.3, fontweight="bold", color="#0891B2")

    # ==========================================================
    # RIGHT SIDE BOTTOM: Resistor + LED (x=72.0..97.0, y=15.0..32.0)
    # ==========================================================
    led_card = patches.FancyBboxPatch(
        (72.0, 15.0), 25.0, 17.0,
        boxstyle="round,pad=0.2,rounding_size=1.0",
        facecolor="#FFFFFF",
        edgecolor="#CBD5E1",
        linewidth=1.3,
        zorder=1,
    )
    ax.add_patch(led_card)
    ax.text(83.2, 29.8, "Indikator Bahaya (LED)", ha="center", va="center",
            fontsize=10.4, fontweight="bold", color="#0F172A", zorder=3)

    # Wire GPIO25 (y=27.0) -> steps down outside led_card at x=69.0 -> y=22.5 -> Resistor -> LED
    ax.plot([bx + bw - 0.48, 69.0, 69.0, 73.5], [27.0, 27.0, 22.5, 22.5], color="#EA580C", lw=2.6, zorder=4)
    ax.text(66.6, 28.0, "GPIO25\nOutput", ha="center", va="bottom", fontsize=8.3, fontweight="bold", color="#EA580C")

    draw_resistor(ax, 73.5, 81.0, 22.5, "220\u2013330 \u03a9")

    # LED symbol at (86.2, 22.5)
    ax.plot([81.0, 84.3], [22.5, 22.5], color="#EA580C", lw=2.4, zorder=4)
    led_glow = patches.Circle((86.2, 22.5), radius=2.6, facecolor="#FECDD3", edgecolor="none", zorder=3)
    ax.add_patch(led_glow)
    led_bulb = patches.Circle((86.2, 22.5), radius=1.8, facecolor="#EF4444", edgecolor="#991B1B", lw=1.6, zorder=5)
    ax.add_patch(led_bulb)
    ax.text(83.3, 19.3, "+ Anoda", ha="center", va="top", fontsize=8.0, fontweight="bold", color="#B91C1C")
    ax.text(89.8, 19.3, "- Katoda", ha="center", va="top", fontsize=8.0, fontweight="bold", color="#1E293B")

    # ==========================================================
    # RIGHT COMMON GND BUS (x=94.2)
    # ==========================================================
    gnd_bus_x = 94.2
    ax.plot([86.7, gnd_bus_x], [37.9, 37.9], color="#1E293B", lw=2.4, zorder=4)
    add_junction(ax, gnd_bus_x, 37.9, "#1E293B")

    ax.plot([88.0, gnd_bus_x], [22.5, 22.5], color="#1E293B", lw=2.4, zorder=4)
    add_junction(ax, gnd_bus_x, 22.5, "#1E293B")

    # ESP32 right GND (y=17.0) -> steps down to y=12.6 -> GND bus
    ax.plot([bx + bw - 0.48, 69.0, 69.0, gnd_bus_x], [17.0, 17.0, 12.6, 12.6], color="#1E293B", lw=2.5, zorder=4)
    ax.text(81.5, 11.4, "Common GND Bus", ha="center", va="top", fontsize=8.5, fontweight="bold", color="#1E293B")

    ax.plot([gnd_bus_x, gnd_bus_x], [37.9, 12.6], color="#1E293B", lw=2.6, zorder=4)
    add_junction(ax, gnd_bus_x, 12.6, "#1E293B")
    add_ground_symbol(ax, gnd_bus_x, 12.6, "#1E293B")

    # ==========================================================
    # FOOTER NOTE BOX
    # ==========================================================
    footer = patches.FancyBboxPatch(
        (3.0, 2.5), 94.0, 5.2,
        boxstyle="round,pad=0.15,rounding_size=0.6",
        facecolor="#EFF6FF",
        edgecolor="#93C5FD",
        linewidth=1.2,
        zorder=2,
    )
    ax.add_patch(footer)
    ax.text(
        50.0, 5.1,
        "Catatan Teknis: GPIO34 merupakan pin input-only pada ESP32 klasik dan berada pada kanal ADC1 sehingga tetap dapat\n"
        "digunakan ketika Wi-Fi aktif. Jangan menghubungkan potensiometer ke pin 5V/VIN karena batas maksimum ADC ESP32 adalah 3,3 V.",
        ha="center", va="center", fontsize=9.1, color="#1E3A8A", fontweight="normal",
    )

    out_dir.mkdir(parents=True, exist_ok=True)
    png_path = out_dir / "rangkaian_esp32_hd.png"
    svg_path = out_dir / "rangkaian_esp32_hd.svg"
    fig.savefig(png_path, dpi=250, bbox_inches="tight", pad_inches=0.12)
    fig.savefig(svg_path, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    return png_path, svg_path


if __name__ == "__main__":
    docs_dir = Path(__file__).resolve().parent.parent / "docs"
    png_out, svg_out = build_diagram(docs_dir)
    print(f"Diagram HD tersimpan: {png_out}")
    print(f"Diagram SVG tersimpan: {svg_out}")
