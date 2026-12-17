#!/usr/bin/env python3
"""Server Room Mission-Control Web Dashboard (MQTT Plain/TLS + SSE + CSV Logger)."""

from __future__ import annotations

import argparse
import csv
import json
import os
import queue
import ssl
import statistics
import sys
import threading
import time
from collections import deque
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import paho.mqtt.client as mqtt

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from recovery_monitor import FIELDNAMES, validate_telemetry  # noqa: E402


def mean_abs_diff(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    return statistics.fmean(abs(curr - prev) for prev, curr in zip(values, values[1:]))


class DashboardHub:
    """Mengelola koneksi MQTT, validasi paket, pencatatan CSV, state UI, dan broadcast SSE."""

    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.topic_prefix = args.topic_prefix.rstrip("/")
        self.default_node = args.node
        self.output_path = Path(args.output)
        self.output_path.parent.mkdir(parents=True, exist_ok=True)

        write_header = not self.output_path.exists() or self.output_path.stat().st_size == 0
        self.output_file = self.output_path.open("a", newline="", encoding="utf-8")
        self.writer = csv.DictWriter(self.output_file, fieldnames=FIELDNAMES)
        if write_header:
            self.writer.writeheader()
            self.output_file.flush()

        self.lock = threading.Lock()
        self.pending_commands: dict[tuple[str, str], float] = {}
        self.last_seq: dict[str, int] = {}
        self.last_boot: dict[str, int] = {}

        self.history: deque[dict[str, object]] = deque(maxlen=180)
        self.ack_history: deque[dict[str, object]] = deque(maxlen=100)
        self.ack_rtts: deque[float] = deque(maxlen=100)
        self.events: deque[dict[str, object]] = deque(maxlen=200)
        self.event_seq = 0
        self.sse_clients: list[queue.Queue[str]] = []

        self.counters: dict[str, int] = {
            "total": 0,
            "telemetry": 0,
            "gap": 0,
            "dup": 0,
            "ooo": 0,
            "malformed": 0,
            "schema": 0,
            "ack": 0,
            "status": 0,
        }
        self.node_state: dict[str, object] = {
            "node": self.default_node,
            "connection": "unknown",
            "broker_connected": False,
            "version": "-",
            "boot_count": "-",
            "buffered": 0,
            "dropped": 0,
            "sample_interval_ms": 2000,
            "tls": 1 if args.tls else 0,
            "last_seen_ts": None,
            "door_changed_ts": None,
        }
        self.latest_telemetry: dict[str, object] | None = None
        self.latest_ack: dict[str, object] | None = None
        self._last_door: int | None = None

        client_id = f"ama-web-dashboard-{int(time.time()) % 100000}"
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)
        if args.username:
            self.client.username_pw_set(args.username, args.password)
        if args.tls:
            if args.cafile:
                self.client.tls_set(ca_certs=args.cafile, cert_reqs=ssl.CERT_REQUIRED)
            else:
                self.client.tls_set(cert_reqs=ssl.CERT_REQUIRED)

        self.client.on_connect = self.on_connect
        self.client.on_disconnect = self.on_disconnect
        self.client.on_message = self.on_message

    def register_sse(self) -> queue.Queue[str]:
        q: queue.Queue[str] = queue.Queue(maxsize=100)
        with self.lock:
            self.sse_clients.append(q)
        return q

    def unregister_sse(self, q: queue.Queue[str]) -> None:
        with self.lock:
            if q in self.sse_clients:
                self.sse_clients.remove(q)

    def _broadcast_unlocked(self, event_name: str, payload: dict[str, object]) -> None:
        encoded = f"event: {event_name}\ndata: {json.dumps(payload, separators=(',', ':'))}\n\n"
        stale: list[queue.Queue[str]] = []
        for q in self.sse_clients:
            try:
                q.put_nowait(encoded)
            except queue.Full:
                stale.append(q)
        for q in stale:
            self.sse_clients.remove(q)

    def _compute_rtt_stats_unlocked(self) -> dict[str, object]:
        rtts = list(self.ack_rtts)
        if not rtts:
            return {"count": 0, "mean_ms": None, "min_ms": None, "max_ms": None, "jitter_ms": None}
        return {
            "count": len(rtts),
            "mean_ms": round(statistics.fmean(rtts), 2),
            "min_ms": round(min(rtts), 2),
            "max_ms": round(max(rtts), 2),
            "jitter_ms": round(mean_abs_diff(rtts), 2),
        }

    def _compute_msg_rate_unlocked(self) -> float:
        pts = list(self.history)[-20:]
        if len(pts) < 2:
            return 0.0
        t0 = float(pts[0]["ts"])
        t1 = float(pts[-1]["ts"])
        return round((len(pts) - 1) / (t1 - t0), 2) if t1 > t0 else 0.0

    def get_snapshot(self) -> dict[str, object]:
        with self.lock:
            return {
                "config": {
                    "host": self.args.host,
                    "port": self.args.port,
                    "tls": self.args.tls,
                    "topic_prefix": self.topic_prefix,
                    "csv_file": self.output_path.name,
                    "csv_path": str(self.output_path),
                },
                "node_state": dict(self.node_state),
                "latest_telemetry": dict(self.latest_telemetry) if self.latest_telemetry else None,
                "latest_ack": dict(self.latest_ack) if self.latest_ack else None,
                "rtt_stats": self._compute_rtt_stats_unlocked(),
                "msg_rate": self._compute_msg_rate_unlocked(),
                "counters": dict(self.counters),
                "history": list(self.history),
                "ack_history": list(self.ack_history),
                "events": list(self.events),
            }

    def send_command(self, node: str, command: str) -> dict[str, object]:
        clean_node = (node or self.default_node).strip()
        clean_cmd = command.strip()
        if not clean_cmd:
            raise ValueError("Perintah tidak boleh kosong")
        topic = f"{self.topic_prefix}/{clean_node}/command"
        with self.lock:
            self.pending_commands[(clean_node, clean_cmd)] = time.time()
        info = self.client.publish(topic, clean_cmd, qos=1, retain=False)
        info.wait_for_publish(timeout=3)
        return {"ok": True, "node": clean_node, "topic": topic, "command": clean_cmd}

    def on_connect(
        self,
        client: mqtt.Client,
        userdata: object,
        flags: mqtt.ConnectFlags,
        reason_code: mqtt.ReasonCode,
        properties: mqtt.Properties | None,
    ) -> None:
        print(f"DASHBOARD MQTT connected host={self.args.host}:{self.args.port} tls={self.args.tls} reason={reason_code}")
        client.subscribe(f"{self.topic_prefix}/+/telemetry", qos=1)
        client.subscribe(f"{self.topic_prefix}/+/status", qos=1)
        client.subscribe(f"{self.topic_prefix}/+/ack", qos=1)
        with self.lock:
            self.node_state["broker_connected"] = True
            self._broadcast_unlocked("broker", {"broker_connected": True})

    def on_disconnect(
        self,
        client: mqtt.Client,
        userdata: object,
        disconnect_flags: mqtt.DisconnectFlags,
        reason_code: mqtt.ReasonCode,
        properties: mqtt.Properties | None,
    ) -> None:
        print(f"DASHBOARD MQTT disconnected reason={reason_code}")
        with self.lock:
            self.node_state["broker_connected"] = False
            self._broadcast_unlocked("broker", {"broker_connected": False})

    def on_message(
        self,
        client: mqtt.Client,
        userdata: object,
        message: mqtt.MQTTMessage,
    ) -> None:
        now = time.time()
        text = message.payload.decode("utf-8", errors="replace")
        parts = message.topic.split("/")
        node = parts[3] if len(parts) > 3 else self.default_node

        row: dict[str, object] = {key: "" for key in FIELDNAMES}
        row["received_at"] = f"{now:.6f}"
        row["topic"] = message.topic
        row["node"] = node
        row["event"] = "message"

        data: object = None
        is_telemetry_point = False
        ack_entry: dict[str, object] | None = None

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
                is_telemetry_point = True
            elif message.topic.endswith("/status"):
                row["event"] = "status"
            elif message.topic.endswith("/ack"):
                row["event"] = "ack"
                cmd = str(data.get("command", "")) if isinstance(data, dict) else ""
                with self.lock:
                    sent_at = self.pending_commands.pop((node, cmd), None)
                rtt_val: float | None = None
                if sent_at is not None:
                    rtt_val = round((now - sent_at) * 1000.0, 2)
                    row["ack_rtt_ms"] = f"{rtt_val:.2f}"
                if isinstance(data, dict):
                    ack_entry = {
                        "ts": now,
                        "node": node,
                        "command": cmd,
                        "status": str(data.get("status", "-")),
                        "rtt_ms": rtt_val,
                        "uptime_ms": data.get("uptime_ms"),
                        "buffered": data.get("buffered", 0),
                        "version": str(data.get("version", "-")),
                    }
        except json.JSONDecodeError:
            if message.topic.endswith("/status") and text in {"online", "offline"}:
                row["event"] = f"status:{text}"
            elif message.topic.endswith("/telemetry") or message.topic.endswith("/ack"):
                row["event"] = "malformed_json"
            else:
                row["event"] = f"raw:{text}"
        except (TypeError, ValueError) as exc:
            row["event"] = f"schema_error:{exc}"

        event_str = str(row["event"])
        with self.lock:
            self.writer.writerow(row)
            self.output_file.flush()

            self.counters["total"] += 1
            if event_str in {"telemetry", "telemetry:reboot"}:
                self.counters["telemetry"] += 1
            elif event_str.startswith("sequence_gap:"):
                self.counters["telemetry"] += 1
                self.counters["gap"] += 1
            elif event_str.startswith("duplicate_seq:"):
                self.counters["dup"] += 1
            elif event_str.startswith("out_of_order:"):
                self.counters["ooo"] += 1
            elif event_str == "malformed_json":
                self.counters["malformed"] += 1
            elif event_str.startswith("schema_error:"):
                self.counters["schema"] += 1
            elif event_str == "ack":
                self.counters["ack"] += 1
            elif event_str.startswith("status"):
                self.counters["status"] += 1

            self.node_state["node"] = row["node"]
            if event_str == "status:offline":
                self.node_state["connection"] = "offline"
            elif event_str == "status:online" or is_telemetry_point or event_str == "ack":
                self.node_state["connection"] = "online"
                self.node_state["last_seen_ts"] = now
            elif event_str == "status" and isinstance(data, dict):
                self.node_state["connection"] = str(data.get("state", "online"))
                self.node_state["last_seen_ts"] = now
                for field in ("version", "boot_count", "buffered", "dropped", "sample_interval_ms", "tls"):
                    if field in data:
                        self.node_state[field] = data[field]

            if is_telemetry_point and isinstance(data, dict):
                door_val = int(data["door"])
                if self._last_door is None or self._last_door != door_val:
                    self.node_state["door_changed_ts"] = now
                    self._last_door = door_val
                self.node_state["boot_count"] = int(data["boot_count"])
                pt = {
                    "ts": now,
                    "seq": int(data["seq"]),
                    "uptime_ms": int(data["uptime_ms"]),
                    "boot_count": int(data["boot_count"]),
                    "pot_adc": int(data["pot_adc"]),
                    "temp_c": round(float(data["temp_c"]), 2),
                    "door": door_val,
                    "led": int(data["led"]),
                    "rssi": int(data["rssi"]),
                    "free_heap": int(data["free_heap"]),
                    "status": str(data["status"]),
                    "err": str(data["err"]),
                    "event": event_str,
                }
                self.latest_telemetry = pt
                if event_str in {"telemetry", "telemetry:reboot"} or event_str.startswith("sequence_gap:"):
                    self.history.append(pt)

            if ack_entry is not None:
                self.latest_ack = ack_entry
                if ack_entry["rtt_ms"] is not None:
                    self.ack_rtts.append(float(ack_entry["rtt_ms"]))
                    self.ack_history.append({"ts": now, "rtt_ms": ack_entry["rtt_ms"], "command": ack_entry["command"]})
                self.node_state["buffered"] = ack_entry["buffered"]
                if ack_entry["version"] != "-":
                    self.node_state["version"] = ack_entry["version"]

            self.event_seq += 1
            ev_obj = {
                "id": self.event_seq,
                "ts": now,
                "time_str": datetime.fromtimestamp(now).strftime("%H:%M:%S"),
                "topic": message.topic,
                "node": row["node"],
                "seq": row["seq"],
                "temp_c": row["temp_c"],
                "door": row["door"],
                "led": row["led"],
                "buffered": row["buffered"],
                "dropped": row["dropped"],
                "status": row["status"],
                "err": row["err"],
                "ack_rtt_ms": row["ack_rtt_ms"],
                "event": event_str,
                "payload_raw": text,
            }
            self.events.append(ev_obj)

            update_msg = {
                "event_item": ev_obj,
                "node_state": dict(self.node_state),
                "latest_telemetry": dict(self.latest_telemetry) if self.latest_telemetry else None,
                "latest_ack": dict(self.latest_ack) if self.latest_ack else None,
                "rtt_stats": self._compute_rtt_stats_unlocked(),
                "msg_rate": self._compute_msg_rate_unlocked(),
                "counters": dict(self.counters),
                "ack_point": self.ack_history[-1] if ack_entry and ack_entry["rtt_ms"] is not None else None,
            }
            self._broadcast_unlocked("update", update_msg)

    def start(self) -> None:
        self.client.connect(self.args.host, self.args.port, keepalive=30)
        self.client.loop_start()

    def stop(self) -> None:
        try:
            self.client.loop_stop()
            self.client.disconnect()
        finally:
            self.output_file.close()


def make_handler(hub: DashboardHub, ui_path: Path):
    class DashboardHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args: object) -> None:
            return

        def _send_json(self, code: int, payload: dict[str, object]) -> None:
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            path = self.path.split("?", 1)[0]
            if path in {"/", "/index.html"}:
                if not ui_path.exists():
                    self.send_error(HTTPStatus.NOT_FOUND, "dashboard_ui.html tidak ditemukan")
                    return
                body = ui_path.read_bytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return

            if path in {"/logo_pens.png", "/favicon.ico"}:
                logo_path = ui_path.parent / "logo_pens.png"
                if not logo_path.exists():
                    self.send_error(HTTPStatus.NOT_FOUND, "logo_pens.png tidak ditemukan")
                    return
                body = logo_path.read_bytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "image/png")
                self.send_header("Cache-Control", "public, max-age=3600")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return

            if path == "/api/snapshot":
                self._send_json(HTTPStatus.OK, hub.get_snapshot())
                return

            if path == "/api/stream":
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "keep-alive")
                self.end_headers()
                q = hub.register_sse()
                try:
                    self.wfile.write(b": connected\n\n")
                    self.wfile.flush()
                    while True:
                        try:
                            msg = q.get(timeout=15)
                        except queue.Empty:
                            msg = ": ping\n\n"
                        self.wfile.write(msg.encode("utf-8"))
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass
                finally:
                    hub.unregister_sse(q)
                return

            self.send_error(HTTPStatus.NOT_FOUND, "Endpoint tidak ditemukan")

        def do_POST(self) -> None:
            path = self.path.split("?", 1)[0]
            if path != "/api/command":
                self.send_error(HTTPStatus.NOT_FOUND, "Endpoint tidak ditemukan")
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
                body = json.loads(raw)
                node = str(body.get("node", hub.default_node))
                command = str(body.get("command", ""))
                res = hub.send_command(node, command)
                self._send_json(HTTPStatus.OK, res)
            except (json.JSONDecodeError, ValueError) as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(exc)})
            except Exception as exc:
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(exc)})

    return DashboardHandler


def build_parser() -> argparse.ArgumentParser:
    project_dir = SCRIPTS_DIR.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--tls", action="store_true", help="Aktifkan MQTT over TLS")
    parser.add_argument("--cafile", default="", help="Path ke ca.crt")
    parser.add_argument("--username", default="")
    parser.add_argument("--password", default=os.environ.get("MQTT_OPERATOR_PASSWORD", ""))
    parser.add_argument("--topic-prefix", default="pens/ama/resilient")
    parser.add_argument("--node", default="SERVER01")
    parser.add_argument("--output", default=str(project_dir / "logs" / "dashboard_log.csv"))
    parser.add_argument("--web-host", default="127.0.0.1")
    parser.add_argument("--web-port", type=int, default=8050)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.tls and args.port == 1883:
        args.port = 8883
    if args.tls and not args.cafile:
        default_ca = SCRIPTS_DIR.parent / "server" / "certs" / "ca.crt"
        if default_ca.exists():
            args.cafile = str(default_ca)

    ui_path = SCRIPTS_DIR / "dashboard_ui.html"
    hub = DashboardHub(args)
    hub.start()

    server = ThreadingHTTPServer((args.web_host, args.web_port), make_handler(hub, ui_path))
    server.daemon_threads = True
    print(f"UI/UX Pro Max Dashboard aktif di http://{args.web_host}:{args.web_port}")
    print(f"Log CSV disimpan ke {args.output}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nDashboard dihentikan")
    finally:
        server.shutdown()
        server.server_close()
        hub.stop()


if __name__ == "__main__":
    main()
