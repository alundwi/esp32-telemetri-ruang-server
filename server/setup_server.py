#!/usr/bin/env python3
"""Menyiapkan sertifikat TLS, file password Mosquitto, dan mosquitto_project.conf."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
from pathlib import Path

from generate_certs import generate_all_certs

USER_PASSWORD_ENV_VARS = [
    ("ama_node", "MQTT_NODE_PASSWORD"),
    ("ama_operator", "MQTT_OPERATOR_PASSWORD"),
    ("guest_user", "MQTT_GUEST_PASSWORD"),
]


def load_users_from_environment() -> list[tuple[str, str]]:
    missing = [env_name for _, env_name in USER_PASSWORD_ENV_VARS if not os.environ.get(env_name)]
    if missing:
        raise ValueError(
            "Set password broker melalui environment variable: " + ", ".join(missing)
        )
    return [
        (username, os.environ[env_name])
        for username, env_name in USER_PASSWORD_ENV_VARS
    ]


def find_mosquitto_passwd() -> str:
    found = shutil.which("mosquitto_passwd")
    if found:
        return found
    candidate = Path(r"C:\Program Files\mosquitto\mosquitto_passwd.exe")
    if candidate.exists():
        return str(candidate)
    raise FileNotFoundError(
        "mosquitto_passwd.exe tidak ditemukan. Pastikan Mosquitto sudah terinstal."
    )


def create_password_file(passwd_path: Path, users: list[tuple[str, str]]) -> None:
    exe = find_mosquitto_passwd()
    if passwd_path.exists():
        passwd_path.unlink()

    for idx, (username, password) in enumerate(users):
        cmd = [exe, "-b"]
        if idx == 0:
            cmd.append("-c")
        cmd.extend([str(passwd_path), username, password])
        subprocess.run(cmd, check=True)

    print(f"Password file dibuat: {passwd_path}")


def write_mosquitto_conf(server_dir: Path, certs_dir: Path, passwd_path: Path, acl_path: Path) -> Path:
    conf_path = server_dir / "mosquitto_project.conf"
    content = (
        "# Konfigurasi Mosquitto Proyek Telemetri Ruang Server (Plain 1883 + TLS 8883 + ACL)\n"
        "allow_anonymous false\n"
        f"password_file {passwd_path.as_posix()}\n"
        f"acl_file {acl_path.as_posix()}\n\n"
        "# Logging ke stdout agar mudah diamati dan disimpan saat pengujian\n"
        "log_dest stdout\n"
        "log_type error\n"
        "log_type warning\n"
        "log_type notice\n"
        "log_type information\n"
        "connection_messages true\n\n"
        "# Listener Plain (untuk perbandingan Wireshark 1883 vs 8883 pada Poin 9)\n"
        "listener 1883 0.0.0.0\n"
        "protocol mqtt\n\n"
        "# Listener MQTT over TLS (target utama proyek)\n"
        "listener 8883 0.0.0.0\n"
        "protocol mqtt\n"
        f"cafile {(certs_dir / 'ca.crt').as_posix()}\n"
        f"certfile {(certs_dir / 'server.crt').as_posix()}\n"
        f"keyfile {(certs_dir / 'server.key').as_posix()}\n"
        "tls_version tlsv1.2\n"
    )
    conf_path.write_text(content, encoding="utf-8")
    print(f"Konfigurasi Mosquitto dibuat: {conf_path}")
    return conf_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--ip",
        action="append",
        default=[],
        help="Alamat IPv4 laptop server untuk ditambahkan ke SAN sertifikat TLS",
    )
    args = parser.parse_args()

    try:
        users = load_users_from_environment()
    except ValueError as exc:
        parser.error(str(exc))

    server_dir = Path(__file__).resolve().parent
    certs_dir = server_dir / "certs"
    passwd_path = server_dir / "passwd.txt"
    acl_path = server_dir / "mosquitto_acl.txt"

    if not acl_path.exists():
        raise FileNotFoundError(f"File ACL tidak ditemukan: {acl_path}")

    generate_all_certs(certs_dir, args.ip)
    create_password_file(passwd_path, users)
    write_mosquitto_conf(server_dir, certs_dir, passwd_path, acl_path)
    print("\nAkun Mosquitto dibuat untuk:")
    for username, _ in users:
        print(f"  - {username}")


if __name__ == "__main__":
    main()
