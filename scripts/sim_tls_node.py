#!/usr/bin/env python3
"""Simulator node ruang server Python untuk menguji Mosquitto TLS, ACL, Last Will, dan Wireshark."""

from __future__ import annotations

import argparse
import json
import os
import random
import ssl
import time
from pathlib import Path

import paho.mqtt.client as mqtt


class SimulatedServerNode:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.node_id = args.node
        self.interval_ms = args.interval
        self.seq = 0
        self.boot_count = 1
        self.led = 0
        self.door = 0
        self.start_time = time.time()
        self.version = "1.0.0-py-sim"

        prefix = f"pens/ama/resilient/{self.node_id}"
        self.topic_telemetry = f"{prefix}/telemetry"
        self.topic_status = f"{prefix}/status"
        self.topic_command = f"{prefix}/command"
        self.topic_ack = f"{prefix}/ack"

        self.client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"ama-sim-{self.node_id}",
        )
        if args.username:
            self.client.username_pw_set(args.username, args.password)
        if args.tls:
            cafile = args.cafile or str(
                Path(__file__).resolve().parent.parent / "server" / "certs" / "ca.crt"
            )
            self.client.tls_set(ca_certs=cafile, cert_reqs=ssl.CERT_REQUIRED)

        self.client.will_set(self.topic_status, payload="offline", qos=0, retain=True)
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message

    def publish_ack(self, command: str, status: str) -> None:
        payload = json.dumps({
            "node": self.node_id,
            "command": command,
            "status": status,
            "uptime_ms": int((time.time() - self.start_time) * 1000),
            "buffered": 0,
            "version": self.version,
        })
        self.client.publish(self.topic_ack, payload, qos=0, retain=False)
        print(f"ACK {payload}")

    def on_connect(
        self,
        client: mqtt.Client,
        userdata: object,
        flags: mqtt.ConnectFlags,
        reason_code: mqtt.ReasonCode,
        properties: mqtt.Properties | None,
    ) -> None:
        print(f"NODE connected host={self.args.host}:{self.args.port} tls={self.args.tls} rc={reason_code}")
        client.subscribe(self.topic_command, qos=1)
        client.publish(self.topic_status, "online", qos=0, retain=True)

    def on_message(
        self,
        client: mqtt.Client,
        userdata: object,
        message: mqtt.MQTTMessage,
    ) -> None:
        cmd = message.payload.decode("utf-8", errors="replace").strip()
        print(f"COMMAND received: {cmd}")
        if cmd == "LED=1":
            self.led = 1
            self.publish_ack(cmd, "OK")
        elif cmd == "LED=0":
            self.led = 0
            self.publish_ack(cmd, "OK")
        elif cmd == "PING":
            self.publish_ack(cmd, "PONG")
        elif cmd.startswith("INTERVAL="):
            try:
                val = int(cmd.split("=", 1)[1])
                if 500 <= val <= 60000:
                    self.interval_ms = val
                    self.publish_ack(cmd, "OK")
                else:
                    self.publish_ack(cmd, "OUT_OF_RANGE")
            except ValueError:
                self.publish_ack(cmd, "OUT_OF_RANGE")
        else:
            self.publish_ack(cmd, "UNKNOWN_COMMAND")

    def run(self) -> None:
        self.client.connect(self.args.host, self.args.port, keepalive=30)
        self.client.loop_start()
        try:
            sent = 0
            while self.args.count <= 0 or sent < self.args.count:
                self.seq += 1
                pot_adc = random.randint(1500, 2600)
                temp_c = round(15.0 + (pot_adc / 4095.0) * 30.0, 2)
                self.door = 1 if (self.seq % 7 == 0) else 0
                status = "ALARM" if (temp_c >= 38.0 or self.door == 1) else ("WARN" if temp_c >= 32.0 else "OK")
                errs = []
                if temp_c >= 38.0:
                    errs.append("OVER_TEMP")
                if self.door == 1:
                    errs.append("DOOR_OPEN")
                err_str = "|".join(errs) if errs else "NONE"
                payload = json.dumps({
                    "node": self.node_id,
                    "seq": self.seq,
                    "uptime_ms": int((time.time() - self.start_time) * 1000),
                    "boot_count": self.boot_count,
                    "pot_adc": pot_adc,
                    "temp_c": temp_c,
                    "door": self.door,
                    "led": self.led,
                    "rssi": -55,
                    "free_heap": 210000,
                    "status": status,
                    "err": err_str,
                })
                self.client.publish(self.topic_telemetry, payload, qos=0, retain=False)
                print(f"PUBLISH seq={self.seq} temp={temp_c}C door={self.door} led={self.led}")
                sent += 1
                time.sleep(self.interval_ms / 1000.0)
        except KeyboardInterrupt:
            print("\nSimulator dihentikan")
        finally:
            self.client.loop_stop()
            self.client.disconnect()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8883)
    parser.add_argument("--tls", action="store_true", help="Gunakan MQTT over TLS")
    parser.add_argument("--cafile", default="", help="Path ke ca.crt")
    parser.add_argument("--username", default="ama_node")
    parser.add_argument("--password", default=os.environ.get("MQTT_NODE_PASSWORD", ""))
    parser.add_argument("--node", default="SERVER01")
    parser.add_argument("--interval", type=int, default=2000)
    parser.add_argument("--count", type=int, default=0, help="Jumlah paket (0 = terus menerus)")
    args = parser.parse_args()
    if args.username and not args.password:
        parser.error("Set --password atau environment variable MQTT_NODE_PASSWORD.")
    SimulatedServerNode(args).run()


if __name__ == "__main__":
    main()
