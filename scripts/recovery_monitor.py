#!/usr/bin/env python3
"""Monitor MQTT (Plain/TLS), validator schema/rentang, logger CSV, dan pengukur RTT ACK."""

from __future__ import annotations

import argparse
import csv
import json
import os
import queue
import ssl
import threading
import time
from pathlib import Path

import paho.mqtt.client as mqtt

FIELDNAMES = [
    "received_at",
    "topic",
    "node",
    "seq",
    "uptime_ms",
    "boot_count",
    "pot_adc",
    "temp_c",
    "door",
    "led",
    "rssi",
    "buffered",
    "dropped",
    "free_heap",
    "status",
    "err",
    "ack_rtt_ms",
    "event",
]

REQUIRED_TELEMETRY_KEYS = {
    "node",
    "seq",
    "uptime_ms",
    "boot_count",
    "pot_adc",
    "temp_c",
    "door",
    "led",
    "rssi",
    "free_heap",
    "status",
    "err",
}

VALID_TELEMETRY_STATUS = {"OK", "WARN", "ALARM"}


def validate_telemetry(data: dict) -> None:
    if not isinstance(data, dict):
        raise ValueError("payload_not_object")
    missing = REQUIRED_TELEMETRY_KEYS.difference(data)
    if missing:
        raise ValueError(f"missing_fields:{sorted(missing)}")

    seq = int(data["seq"])
    boot_count = int(data["boot_count"])
    pot_adc = int(data["pot_adc"])
    temp_c = float(data["temp_c"])
    door = int(data["door"])
    led = int(data["led"])
    status = data["status"]
    err = data["err"]

    if seq < 1:
        raise ValueError(f"seq_out_of_range:{seq}")
    if boot_count < 1:
        raise ValueError(f"boot_count_out_of_range:{boot_count}")
    if not 0 <= pot_adc <= 4095:
        raise ValueError(f"pot_adc_out_of_range:{pot_adc}")
    if not 10.0 <= temp_c <= 60.0:
        raise ValueError(f"temp_c_out_of_range:{temp_c}")
    if door not in (0, 1) or led not in (0, 1):
        raise ValueError(f"digital_out_of_range:door={door},led={led}")
    if not isinstance(status, str) or status not in VALID_TELEMETRY_STATUS:
        raise ValueError(f"status_invalid:{status}")
    if not isinstance(err, str) or not err.strip():
        raise ValueError("err_invalid")


class RecoveryMonitor:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.topic_prefix = args.topic_prefix.rstrip("/")
        self.output_path = Path(args.output)
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        write_header = not self.output_path.exists() or self.output_path.stat().st_size == 0
        self.output_file = self.output_path.open("a", newline="", encoding="utf-8")
        self.writer = csv.DictWriter(self.output_file, fieldnames=FIELDNAMES)
        if write_header:
            self.writer.writeheader()
            self.output_file.flush()

        self.command_queue: queue.Queue[str] = queue.Queue()
        self.pending_commands: dict[tuple[str, str], float] = {}
        self.last_seq: dict[str, int] = {}
        self.last_boot: dict[str, int] = {}
        self.lock = threading.Lock()

        client_id = f"ama-recovery-monitor-{int(time.time()) % 100000}"
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)
        if args.username:
            self.client.username_pw_set(args.username, args.password)
        if args.tls:
            if args.cafile:
                self.client.tls_set(ca_certs=args.cafile, cert_reqs=ssl.CERT_REQUIRED)
            else:
                self.client.tls_set(cert_reqs=ssl.CERT_REQUIRED)
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message

    def on_connect(
        self,
        client: mqtt.Client,
        userdata: object,
        flags: mqtt.ConnectFlags,
        reason_code: mqtt.ReasonCode,
        properties: mqtt.Properties | None,
    ) -> None:
        print(f"MQTT connected host={self.args.host}:{self.args.port} tls={self.args.tls} reason={reason_code}")
        client.subscribe(f"{self.topic_prefix}/+/telemetry", qos=1)
        client.subscribe(f"{self.topic_prefix}/+/status", qos=1)
        client.subscribe(f"{self.topic_prefix}/+/ack", qos=1)

    def on_message(
        self,
        client: mqtt.Client,
        userdata: object,
        message: mqtt.MQTTMessage,
    ) -> None:
        now = time.time()
        text = message.payload.decode("utf-8", errors="replace")
        parts = message.topic.split("/")
        node = parts[3] if len(parts) > 3 else "UNKNOWN"

        row: dict[str, object] = {key: "" for key in FIELDNAMES}
        row["received_at"] = f"{now:.6f}"
        row["topic"] = message.topic
        row["node"] = node
        row["event"] = "message"

        try:
            data = json.loads(text)
            if isinstance(data, dict):
                for key in (
                    "node",
                    "seq",
                    "uptime_ms",
                    "boot_count",
                    "pot_adc",
                    "temp_c",
                    "door",
                    "led",
                    "rssi",
                    "buffered",
                    "dropped",
                    "free_heap",
                    "status",
                    "err",
                ):
                    if key in data:
                        row[key] = data[key]

            if message.topic.endswith("/telemetry"):
                validate_telemetry(data)
                seq = int(data["seq"])
                boot = int(data["boot_count"])
                with self.lock:
                    prev_seq = self.last_seq.get(node)
                    prev_boot = self.last_boot.get(node)
                    if prev_seq is None:
                        row["event"] = "telemetry"
                        self.last_seq[node] = seq
                        self.last_boot[node] = boot
                    elif prev_boot is not None and boot > prev_boot and seq == 1:
                        row["event"] = "telemetry:reboot"
                        self.last_seq[node] = seq
                        self.last_boot[node] = boot
                    elif seq == prev_seq:
                        row["event"] = f"duplicate_seq:{seq}"
                    elif seq < prev_seq:
                        row["event"] = f"out_of_order:{prev_seq}->{seq}"
                    elif seq > prev_seq + 1:
                        row["event"] = f"sequence_gap:{prev_seq}->{seq}"
                        self.last_seq[node] = seq
                        self.last_boot[node] = boot
                    else:
                        row["event"] = "telemetry"
                        self.last_seq[node] = seq
                        self.last_boot[node] = boot
            elif message.topic.endswith("/status"):
                row["event"] = "status"
            elif message.topic.endswith("/ack"):
                row["event"] = "ack"
                cmd = str(data.get("command", ""))
                with self.lock:
                    sent_at = self.pending_commands.pop((node, cmd), None)
                if sent_at is not None:
                    row["ack_rtt_ms"] = f"{(now - sent_at) * 1000.0:.2f}"
        except json.JSONDecodeError:
            if message.topic.endswith("/status") and text in {"online", "offline"}:
                row["event"] = f"status:{text}"
            elif message.topic.endswith("/telemetry") or message.topic.endswith("/ack"):
                row["event"] = "malformed_json"
            else:
                row["event"] = f"raw:{text}"
        except (TypeError, ValueError) as exc:
            row["event"] = f"schema_error:{exc}"

        with self.lock:
            self.writer.writerow(row)
            self.output_file.flush()

        extra = f" rtt={row['ack_rtt_ms']}ms" if row["ack_rtt_ms"] != "" else ""
        print(
            f"{str(row['event']):22s} node={row['node']} seq={row['seq']} "
            f"temp={row['temp_c']} door={row['door']} led={row['led']} "
            f"st={row.get('status', '')} err={row.get('err', '')} "
            f"buf={row['buffered']}{extra}"
        )

    def input_worker(self) -> None:
        while True:
            try:
                entry = input().strip()
            except EOFError:
                return
            if entry:
                self.command_queue.put(entry)

    def run(self) -> None:
        threading.Thread(target=self.input_worker, daemon=True).start()
        self.client.connect(self.args.host, self.args.port, keepalive=30)
        self.client.loop_start()
        print("Ketik perintah (misal: SERVER01 LED=1, SERVER01 INTERVAL=1000, SERVER01 PING) + Enter:")
        try:
            while True:
                try:
                    entry = self.command_queue.get(timeout=0.2)
                except queue.Empty:
                    continue
                parts = entry.split(maxsplit=1)
                if len(parts) != 2:
                    print("Format perintah: <NODE_ID> <COMMAND>, contoh: SERVER01 LED=1")
                    continue
                node, command = parts[0], parts[1].strip()
                topic = f"{self.topic_prefix}/{node}/command"
                with self.lock:
                    self.pending_commands[(node, command)] = time.time()
                info = self.client.publish(topic, command, qos=1, retain=False)
                info.wait_for_publish()
                print(f"COMMAND -> {topic} : {command}")
        except KeyboardInterrupt:
            print("\nMonitor dihentikan")
        finally:
            self.client.loop_stop()
            self.client.disconnect()
            self.output_file.close()


def build_parser() -> argparse.ArgumentParser:
    default_out = Path(__file__).resolve().parent.parent / "logs" / "recovery_log.csv"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--tls", action="store_true", help="Aktifkan TLS")
    parser.add_argument("--cafile", default="", help="Path ke ca.crt")
    parser.add_argument("--username", default="")
    parser.add_argument("--password", default=os.environ.get("MQTT_OPERATOR_PASSWORD", ""))
    parser.add_argument("--topic-prefix", default="pens/ama/resilient")
    parser.add_argument("--output", default=str(default_out))
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.tls and args.port == 1883:
        args.port = 8883
    RecoveryMonitor(args).run()


if __name__ == "__main__":
    main()
