#!/usr/bin/env python3
"""Generate Root CA, Server TLS cert (with IP SAN), invalid CA test cert, and C++ header snippet."""

from __future__ import annotations

import argparse
import datetime as dt
import ipaddress
import socket
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID


def detect_local_ipv4s() -> list[str]:
    ips: set[str] = {"127.0.0.1"}
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip_str = info[4][0]
            if not ip_str.startswith("127."):
                ips.add(ip_str)
    except OSError:
        pass
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            ips.add(sock.getsockname()[0])
    except OSError:
        pass
    return sorted(ips)


def generate_all_certs(certs_dir: Path, extra_ips: list[str], days: int = 365) -> None:
    certs_dir.mkdir(parents=True, exist_ok=True)
    now = dt.datetime.now(dt.timezone.utc)
    not_before = now - dt.timedelta(minutes=5)
    not_after = now + dt.timedelta(days=days)

    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ca_subject = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "ID"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "PENS Teknik Telekomunikasi"),
        x509.NameAttribute(NameOID.COMMON_NAME, "AMA-RuangServer-RootCA"),
    ])
    ca_cert = (
        x509.CertificateBuilder()
        .subject_name(ca_subject)
        .issuer_name(ca_subject)
        .public_key(ca_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(not_before)
        .not_valid_after(not_after)
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                key_encipherment=False,
                content_commitment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=True,
                crl_sign=True,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(
            x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()),
            critical=False,
        )
        .sign(private_key=ca_key, algorithm=hashes.SHA256())
    )

    server_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    server_subject = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "ID"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "PENS Teknik Telekomunikasi"),
        x509.NameAttribute(NameOID.COMMON_NAME, "ama-broker.local"),
    ])

    san_entries: list[x509.GeneralName] = [
        x509.DNSName("localhost"),
        x509.DNSName("ama-broker.local"),
    ]
    all_ips = set(detect_local_ipv4s())
    for ip_str in extra_ips:
        if ip_str.strip():
            all_ips.add(ip_str.strip())
    for ip_str in sorted(all_ips):
        san_entries.append(x509.IPAddress(ipaddress.ip_address(ip_str)))

    server_cert = (
        x509.CertificateBuilder()
        .subject_name(server_subject)
        .issuer_name(ca_subject)
        .public_key(server_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(not_before)
        .not_valid_after(not_after)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                key_encipherment=True,
                content_commitment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(
            x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]),
            critical=False,
        )
        .add_extension(x509.SubjectAlternativeName(san_entries), critical=False)
        .add_extension(
            x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()),
            critical=False,
        )
        .sign(private_key=ca_key, algorithm=hashes.SHA256())
    )

    ca_key_pem = ca_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.TraditionalOpenSSL,
        serialization.NoEncryption(),
    )
    ca_cert_pem = ca_cert.public_bytes(serialization.Encoding.PEM)
    server_key_pem = server_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.TraditionalOpenSSL,
        serialization.NoEncryption(),
    )
    server_cert_pem = server_cert.public_bytes(serialization.Encoding.PEM)

    (certs_dir / "ca.key").write_bytes(ca_key_pem)
    (certs_dir / "ca.crt").write_bytes(ca_cert_pem)
    (certs_dir / "server.key").write_bytes(server_key_pem)
    (certs_dir / "server.crt").write_bytes(server_cert_pem)

    # Buat ca_invalid.crt (sertifikat CA terpisah / dimodifikasi untuk uji penolakan TLS)
    bad_ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    bad_ca_subject = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "ID"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Untrusted Test CA"),
        x509.NameAttribute(NameOID.COMMON_NAME, "Invalid-Untrusted-CA"),
    ])
    bad_ca_cert = (
        x509.CertificateBuilder()
        .subject_name(bad_ca_subject)
        .issuer_name(bad_ca_subject)
        .public_key(bad_ca_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(not_before)
        .not_valid_after(not_after)
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(private_key=bad_ca_key, algorithm=hashes.SHA256())
    )
    (certs_dir / "ca_invalid.crt").write_bytes(
        bad_ca_cert.public_bytes(serialization.Encoding.PEM)
    )

    ca_text = ca_cert_pem.decode("ascii").strip()
    snippet = (
        "// Tempel isi variabel ini ke PROJECT/firmware/include/config.h pada bagian ROOT_CA\n"
        "static const char ROOT_CA[] PROGMEM = R\"EOF(\n"
        f"{ca_text}\n"
        ")EOF\";\n"
    )
    (certs_dir / "root_ca_snippet.h").write_text(snippet, encoding="utf-8")

    print(f"Sertifikat TLS berhasil dibuat di: {certs_dir}")
    print(f"SAN IPv4 aktif pada server.crt : {sorted(all_ips)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--ip",
        action="append",
        default=[],
        help="Alamat IPv4 tambahan untuk dimasukkan ke SAN server.crt (bisa diulang)",
    )
    parser.add_argument(
        "--out-dir",
        default=str(Path(__file__).resolve().parent / "certs"),
        help="Direktori output sertifikat",
    )
    args = parser.parse_args()
    generate_all_certs(Path(args.out_dir), args.ip)


if __name__ == "__main__":
    main()
