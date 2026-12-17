#!/usr/bin/env python3
"""Pengujian otomatis Packet Integrity (Pengujian Proyek #3: normal, duplicate, gap, out-of-order, malformed JSON, schema error, dan reboot)."""

from __future__ import annotations

import argparse
import csv
import json
import os
import ssl
import threading
import time
from pathlib import Path

import paho.mqtt.client as mqtt

from recovery_monitor import RecoveryMonitor


def make_payload(
    seq: int,
    boot_count: int = 1,
    pot_adc: int = 2048,
    temp_c: float = 29.50,
    door: int = 0,
    led: int = 0,
    status: str = "OK",
    err: str = "NONE",
) -> str:
    return json.dumps({
        "node": "SERVER01",
        "seq": seq,
        "uptime_ms": seq * 1000,
        "boot_count": boot_count,
        "pot_adc": pot_adc,
        "temp_c": temp_c,
        "door": door,
        "led": led,
        "rssi": -55,
        "free_heap": 210000,
        "status": status,
        "err": err,
    })


def run_integrity_suite(args: argparse.Namespace) -> int:
    csv_path = Path(args.csv)
    if csv_path.exists():
        csv_path.unlink()

    monitor_args = argparse.Namespace(
        host=args.host,
        port=args.port,
        tls=args.tls,
        cafile=args.cafile if args.tls else "",
        username=args.operator_user,
        password=args.operator_pass,
        topic_prefix="pens/ama/resilient",
        output=str(csv_path),
    )

    monitor = RecoveryMonitor(monitor_args)
    connected_evt = threading.Event()
    orig_on_connect = monitor.on_connect

    def on_connect_wrap(client, userdata, flags, reason_code, properties) -> None:
        orig_on_connect(client, userdata, flags, reason_code, properties)
        if reason_code == 0:
            connected_evt.set()

    monitor.client.on_connect = on_connect_wrap
    monitor.client.connect(args.host, args.port, keepalive=30)
    monitor.client.loop_start()
    if not connected_evt.wait(timeout=5):
        monitor.client.loop_stop()
        monitor.client.disconnect()
        monitor.output_file.close()
        raise RuntimeError("RecoveryMonitor gagal terhubung ke broker")
    time.sleep(0.3)

    pub_connected = threading.Event()
    pub = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"ama-integrity-pub-{int(time.time() * 1000) % 100000}",
    )
    pub.username_pw_set(args.node_user, args.node_pass)
    if args.tls:
        pub.tls_set(ca_certs=args.cafile, cert_reqs=ssl.CERT_REQUIRED)
    pub.on_connect = lambda c, u, f, rc, p: pub_connected.set() if rc == 0 else None
    pub.connect(args.host, args.port, keepalive=30)
    pub.loop_start()
    if not pub_connected.wait(timeout=5):
        raise RuntimeError("Publisher uji gagal terhubung ke broker")

    topic = "pens/ama/resilient/SERVER01/telemetry"
    cases = [
        ("1a. Normal seq=1", make_payload(seq=1)),
        ("1b. Normal seq=2", make_payload(seq=2)),
        ("2. Duplicate seq=2", make_payload(seq=2)),
        ("3. Sequence gap (2->5)", make_payload(seq=5)),
        ("4. Out-of-order (5->3)", make_payload(seq=3)),
        ("5. Malformed JSON", '{"node":"SERVER01","seq":6,BROKEN'),
        ("6. Schema/range error (temp_c=99.5, status=INVALID)", make_payload(seq=6, temp_c=99.5, status="INVALID")),
        ("7. Reboot reset (boot_count=2, seq=1)", make_payload(seq=1, boot_count=2)),
    ]

    for _, payload in cases:
        info = pub.publish(topic, payload, qos=1)
        info.wait_for_publish(timeout=2)
        time.sleep(0.15)

    deadline = time.time() + 3.0
    rows: list[dict[str, str]] = []
    while time.time() < deadline:
        with csv_path.open("r", newline="", encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f) if r.get("topic") == topic]
        if len(rows) >= len(cases):
            break
        time.sleep(0.1)

    pub.loop_stop()
    pub.disconnect()
    monitor.client.loop_stop()
    monitor.client.disconnect()
    monitor.output_file.close()

    events = [r.get("event", "") for r in rows]
    checks = [
        (
            "1. Normal berurutan (seq=1 & seq=2 -> telemetry)",
            len(events) >= 2 and events[0] == "telemetry" and events[1] == "telemetry",
            f"events={events[:2]}",
        ),
        (
            "2. Duplicate sequence (seq=2 -> duplicate_seq:2)",
            any(e == "duplicate_seq:2" for e in events),
            next((e for e in events if "duplicate" in e), "not_found"),
        ),
        (
            "3. Sequence gap (2->5 -> sequence_gap:2->5)",
            any(e == "sequence_gap:2->5" for e in events),
            next((e for e in events if "sequence_gap" in e), "not_found"),
        ),
        (
            "4. Out-of-order (5->3 -> out_of_order:5->3)",
            any(e == "out_of_order:5->3" for e in events),
            next((e for e in events if "out_of_order" in e), "not_found"),
        ),
        (
            "5. Malformed JSON -> malformed_json",
            any(e == "malformed_json" for e in events),
            next((e for e in events if e == "malformed_json"), "not_found"),
        ),
        (
            "6. Schema/range error -> schema_error:*",
            any(e.startswith("schema_error:") for e in events),
            next((e for e in events if e.startswith("schema_error:")), "not_found"),
        ),
        (
            "7. Reboot reset (boot_count=2, seq=1 -> telemetry:reboot)",
            any(e == "telemetry:reboot" for e in events),
            next((e for e in events if e == "telemetry:reboot"), "not_found"),
        ),
    ]

    passed = sum(1 for _, ok, _ in checks if ok)
    lines = [
        "HASIL PENGUJIAN PACKET INTEGRITY (PENGUJIAN PROYEK #3)",
        f"Target Broker : {args.host}:{args.port} (tls={args.tls})",
        f"CSV Uji       : {csv_path}",
        "=" * 76,
    ]
    for title, ok, detail in checks:
        lines.append(f"[{'PASS' if ok else 'FAIL'}] {title}")
        lines.append(f"       Detail: {detail}")
    lines.append("=" * 76)
    lines.append(f"Ringkasan: {passed}/{len(checks)} skenario LULUS")

    report = "\n".join(lines) + "\n"
    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report, encoding="utf-8")
    print(report)
    return 0 if passed == len(checks) else 1


def main() -> int:
    project_dir = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8883)
    parser.add_argument("--plain", action="store_true", help="Gunakan Plain MQTT tanpa TLS")
    parser.add_argument("--cafile", default=str(project_dir / "server" / "certs" / "ca.crt"))
    parser.add_argument("--node-user", default="ama_node")
    parser.add_argument("--node-pass", default=os.environ.get("MQTT_NODE_PASSWORD", ""))
    parser.add_argument("--operator-user", default="ama_operator")
    parser.add_argument("--operator-pass", default=os.environ.get("MQTT_OPERATOR_PASSWORD", ""))
    parser.add_argument("--csv", default=str(project_dir / "logs" / "packet_integrity_test.csv"))
    parser.add_argument("--report", default=str(project_dir / "test_results" / "packet_integrity_report.txt"))
    args = parser.parse_args()
    if not args.node_pass or not args.operator_pass:
        parser.error(
            "Set MQTT_NODE_PASSWORD dan MQTT_OPERATOR_PASSWORD sebelum menjalankan pengujian."
        )
    args.tls = not args.plain
    if args.plain and args.port == 8883:
        args.port = 1883
    return run_integrity_suite(args)


if __name__ == "__main__":
    raise SystemExit(main())
