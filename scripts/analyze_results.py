#!/usr/bin/env python3
"""Menganalisis CSV keluaran recovery_monitor.py dan membuat grafik metrik untuk laporan."""

from __future__ import annotations

import argparse
import csv
import statistics
from pathlib import Path

import matplotlib.pyplot as plt


def mean_abs_diff(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    diffs = [abs(curr - prev) for prev, curr in zip(values, values[1:])]
    return statistics.fmean(diffs)


def analyze_csv(input_path: Path, out_prefix: Path) -> None:
    rows: list[dict[str, str]] = []
    with input_path.open("r", newline="", encoding="utf-8") as handle:
        rows.extend(csv.DictReader(handle))

    if not rows:
        raise SystemExit(f"File CSV kosong: {input_path}")

    telemetry_rows = [
        r for r in rows
        if r.get("event") in {"telemetry", "telemetry:reboot"}
        or str(r.get("event", "")).startswith("sequence_gap:")
    ]
    gap_rows = [r for r in rows if str(r.get("event", "")).startswith("sequence_gap:")]
    dup_rows = [r for r in rows if str(r.get("event", "")).startswith("duplicate_seq:")]
    ooo_rows = [r for r in rows if str(r.get("event", "")).startswith("out_of_order:")]
    malformed_rows = [r for r in rows if r.get("event") == "malformed_json"]
    schema_errors = [r for r in rows if str(r.get("event", "")).startswith("schema_error:")]
    ack_rtts = [float(r["ack_rtt_ms"]) for r in rows if r.get("ack_rtt_ms")]
    rssis = [float(r["rssi"]) for r in telemetry_rows if r.get("rssi")]
    heaps = [float(r["free_heap"]) for r in telemetry_rows if r.get("free_heap")]

    if len(telemetry_rows) >= 2:
        t0 = float(telemetry_rows[0]["received_at"])
        t1 = float(telemetry_rows[-1]["received_at"])
        msg_rate = (len(telemetry_rows) - 1) / (t1 - t0) if t1 > t0 else 0.0
    else:
        msg_rate = 0.0

    summary_lines = [
        "RINGKASAN ANALISIS LOG TELEMETRI",
        f"Input CSV        : {input_path}",
        "=" * 60,
        f"Total baris log  : {len(rows)}",
        f"Telemetry valid  : {len(telemetry_rows)}",
        f"Sequence gap     : {len(gap_rows)}",
        f"Duplicate seq    : {len(dup_rows)}",
        f"Out of order     : {len(ooo_rows)}",
        f"Malformed JSON   : {len(malformed_rows)}",
        f"Schema error     : {len(schema_errors)}",
        f"Message rate     : {msg_rate:.3f} msg/s",
        f"RSSI rata-rata   : {statistics.fmean(rssis):.2f} dBm" if rssis else "RSSI rata-rata   : -",
        f"Free heap avg    : {statistics.fmean(heaps):.0f} byte" if heaps else "Free heap avg    : -",
    ]
    if ack_rtts:
        summary_lines.extend([
            f"ACK RTT jumlah   : {len(ack_rtts)}",
            f"ACK RTT mean     : {statistics.fmean(ack_rtts):.2f} ms",
            f"ACK RTT min/max  : {min(ack_rtts):.2f} / {max(ack_rtts):.2f} ms",
            f"ACK Jitter       : {mean_abs_diff(ack_rtts):.2f} ms",
        ])
    else:
        summary_lines.append("ACK RTT          : belum ada sampel command-ACK")
    summary_lines.append("=" * 60)

    summary_text = "\n".join(summary_lines) + "\n"
    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    summary_path = Path(f"{out_prefix}_summary.txt")
    summary_path.write_text(summary_text, encoding="utf-8")
    print(summary_text)

    if telemetry_rows:
        seqs = [int(r["seq"]) for r in telemetry_rows if r["seq"]]
        temps = [float(r["temp_c"]) for r in telemetry_rows if r["temp_c"]]
        t0 = float(telemetry_rows[0]["received_at"])
        rel_times = [float(r["received_at"]) - t0 for r in telemetry_rows]

        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
        ax1.plot(rel_times[: len(temps)], temps, marker=".", linewidth=1.2)
        ax1.set_ylabel("Suhu Simulasi (C)")
        ax1.set_title("Profil Telemetri & Sequence Over Time")
        ax1.grid(True, alpha=0.3)

        ax2.plot(rel_times[: len(seqs)], seqs, marker=".", color="#0b5d3b", linewidth=1.2)
        ax2.set_xlabel("Waktu Relatif (detik)")
        ax2.set_ylabel("Sequence Number")
        ax2.grid(True, alpha=0.3)

        plt.tight_layout()
        chart_path = Path(f"{out_prefix}_telemetry.png")
        plt.savefig(chart_path, dpi=180)
        plt.close()
        print(f"Grafik tersimpan: {chart_path}")


def main() -> None:
    project_dir = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "input",
        nargs="?",
        default=str(project_dir / "logs" / "recovery_log.csv"),
    )
    parser.add_argument(
        "--output-prefix",
        default=str(project_dir / "test_results" / "analisis"),
    )
    args = parser.parse_args()
    analyze_csv(Path(args.input), Path(args.output_prefix))


if __name__ == "__main__":
    main()
