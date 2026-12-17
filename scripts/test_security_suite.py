#!/usr/bin/env python3
"""Pengujian otomatis 5 skenario keamanan Mosquitto (TLS valid, CA rusak, auth salah, dan Topic ACL)."""

from __future__ import annotations

import argparse
import json
import os
import ssl
import threading
import time
from pathlib import Path

import paho.mqtt.client as mqtt


class OperatorWatcher:
    def __init__(self, host: str, port: int, cafile: str, password: str) -> None:
        self.received: list[tuple[str, str]] = []
        self.lock = threading.Lock()
        self.connected = threading.Event()
        self.client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id="ama-sec-test-operator",
        )
        self.client.username_pw_set("ama_operator", password)
        self.client.tls_set(ca_certs=cafile, cert_reqs=ssl.CERT_REQUIRED)
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self.host = host
        self.port = port

    def _on_connect(self, client, userdata, flags, reason_code, properties) -> None:
        if reason_code == 0:
            client.subscribe("pens/ama/#", qos=1)
            self.connected.set()

    def _on_message(self, client, userdata, message) -> None:
        with self.lock:
            self.received.append((message.topic, message.payload.decode("utf-8", errors="replace")))

    def start(self) -> None:
        self.client.connect(self.host, self.port, keepalive=30)
        self.client.loop_start()
        if not self.connected.wait(timeout=5):
            raise RuntimeError("OperatorWatcher gagal terhubung ke broker TLS")
        time.sleep(0.3)

    def clear(self) -> None:
        with self.lock:
            self.received.clear()

    def wait_for_marker(self, marker: str, timeout: float = 2.0) -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            with self.lock:
                if any(marker in payload for _, payload in self.received):
                    return True
            time.sleep(0.05)
        return False

    def stop(self) -> None:
        self.client.loop_stop()
        self.client.disconnect()


def connect_and_publish(
    host: str,
    port: int,
    cafile: str | None,
    username: str,
    password: str,
    topic: str,
    payload: str,
) -> tuple[bool, str]:
    connected_evt = threading.Event()
    result: dict[str, object] = {"rc": None}

    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"ama-sec-probe-{int(time.time() * 1000) % 100000}",
    )
    client.username_pw_set(username, password)
    if cafile is not None:
        client.tls_set(ca_certs=cafile, cert_reqs=ssl.CERT_REQUIRED)

    def on_connect(c, u, f, reason_code, props) -> None:
        result["rc"] = str(reason_code)
        connected_evt.set()

    client.on_connect = on_connect
    try:
        client.connect(host, port, keepalive=15)
        client.loop_start()
        if not connected_evt.wait(timeout=4):
            return False, "connect_timeout"
        rc_str = str(result["rc"])
        if rc_str != "Success" and rc_str != "0":
            return False, f"connect_rejected:{rc_str}"
        info = client.publish(topic, payload, qos=1)
        info.wait_for_publish(timeout=2)
        return True, "published"
    except ssl.SSLError as exc:
        return False, f"SSLError:{exc}"
    except OSError as exc:
        return False, f"OSError:{exc}"
    finally:
        try:
            client.loop_stop()
            client.disconnect()
        except Exception:
            pass


def run_suite(
    host: str,
    tls_port: int,
    ca_valid: Path,
    ca_invalid: Path,
    report_path: Path,
    node_password: str,
    operator_password: str,
    guest_password: str,
) -> int:
    watcher = OperatorWatcher(host, tls_port, str(ca_valid), operator_password)
    watcher.start()
    results: list[tuple[str, bool, str]] = []

    try:
        # 1. TLS Valid + ACL Sah
        watcher.clear()
        marker_1 = "SEC_TEST_VALID_TLS_1"
        ok_pub, detail_1 = connect_and_publish(
            host,
            tls_port,
            str(ca_valid),
            "ama_node",
            node_password,
            "pens/ama/resilient/SERVER01/telemetry",
            json.dumps({"marker": marker_1}),
        )
        got_1 = ok_pub and watcher.wait_for_marker(marker_1, timeout=2.5)
        results.append((
            "1. TLS Valid + ACL Sah (ama_node -> telemetry)",
            got_1,
            f"{detail_1}, delivered_to_operator={got_1}",
        ))

        # 2. TLS CA Rusak / Tidak Terpercaya
        ok_2, detail_2 = connect_and_publish(
            host,
            tls_port,
            str(ca_invalid),
            "ama_node",
            node_password,
            "pens/ama/resilient/SERVER01/telemetry",
            "SHOULD_FAIL_TLS",
        )
        passed_2 = (not ok_2) and ("SSLError" in detail_2)
        results.append((
            "2. TLS CA Invalid (ca_invalid.crt harus gagal handshake)",
            passed_2,
            detail_2,
        ))

        # 3. Autentikasi Salah
        ok_3, detail_3 = connect_and_publish(
            host,
            tls_port,
            str(ca_valid),
            "ama_node",
            "password_salah",
            "pens/ama/resilient/SERVER01/telemetry",
            "SHOULD_FAIL_AUTH",
        )
        passed_3 = (not ok_3) and ("connect_rejected" in detail_3)
        results.append((
            "3. Autentikasi Salah (harus ditolak broker)",
            passed_3,
            detail_3,
        ))

        # 4. Topic ACL: guest_user mencoba publish ke telemetry SERVER01
        watcher.clear()
        marker_4 = "SEC_TEST_GUEST_DENIED_4"
        _, detail_4 = connect_and_publish(
            host,
            tls_port,
            str(ca_valid),
            "guest_user",
            guest_password,
            "pens/ama/resilient/SERVER01/telemetry",
            json.dumps({"marker": marker_4}),
        )
        leaked_4 = watcher.wait_for_marker(marker_4, timeout=1.2)
        results.append((
            "4. Topic ACL (guest_user publish ke telemetry harus diblokir)",
            not leaked_4,
            f"{detail_4}, delivered_to_operator={leaked_4}",
        ))

        # 5. Topic ACL: ama_node mencoba publish ke command (hanya punya izin read)
        watcher.clear()
        marker_5 = "SEC_TEST_NODE_CMD_DENIED_5"
        _, detail_5 = connect_and_publish(
            host,
            tls_port,
            str(ca_valid),
            "ama_node",
            node_password,
            "pens/ama/resilient/SERVER01/command",
            marker_5,
        )
        leaked_5 = watcher.wait_for_marker(marker_5, timeout=1.2)
        results.append((
            "5. Topic ACL (ama_node publish ke command harus diblokir)",
            not leaked_5,
            f"{detail_5}, delivered_to_operator={leaked_5}",
        ))
    finally:
        watcher.stop()

    report_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "HASIL PENGUJIAN KEAMANAN MQTT TLS & TOPIC ACL",
        f"Target Broker : {host}:{tls_port}",
        "=" * 76,
    ]
    passed_count = 0
    for name, passed, detail in results:
        status = "PASS" if passed else "FAIL"
        if passed:
            passed_count += 1
        lines.append(f"[{status}] {name}")
        lines.append(f"       Detail: {detail}")
    lines.append("=" * 76)
    lines.append(f"Ringkasan: {passed_count}/{len(results)} skenario LULUS")

    report_text = "\n".join(lines) + "\n"
    report_path.write_text(report_text, encoding="utf-8")
    print(report_text)
    return 0 if passed_count == len(results) else 1


def main() -> int:
    project_dir = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--tls-port", type=int, default=8883)
    parser.add_argument("--ca-valid", default=str(project_dir / "server" / "certs" / "ca.crt"))
    parser.add_argument("--ca-invalid", default=str(project_dir / "server" / "certs" / "ca_invalid.crt"))
    parser.add_argument(
        "--report",
        default=str(project_dir / "test_results" / "security_test_report.txt"),
    )
    args = parser.parse_args()
    passwords = {
        "MQTT_NODE_PASSWORD": os.environ.get("MQTT_NODE_PASSWORD", ""),
        "MQTT_OPERATOR_PASSWORD": os.environ.get("MQTT_OPERATOR_PASSWORD", ""),
        "MQTT_GUEST_PASSWORD": os.environ.get("MQTT_GUEST_PASSWORD", ""),
    }
    missing = [name for name, value in passwords.items() if not value]
    if missing:
        parser.error("Set environment variable: " + ", ".join(missing))
    return run_suite(
        args.host,
        args.tls_port,
        Path(args.ca_valid),
        Path(args.ca_invalid),
        Path(args.report),
        passwords["MQTT_NODE_PASSWORD"],
        passwords["MQTT_OPERATOR_PASSWORD"],
        passwords["MQTT_GUEST_PASSWORD"],
    )


if __name__ == "__main__":
    raise SystemExit(main())
