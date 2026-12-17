# Prosedur Pengerjaan Project – Node Telemetri Ruang Server

**Hardware:** ESP32 DevKit · Potensiometer 10 kΩ · Push button · LED (+ resistor 220–330 Ω) · breadboard & jumper · kabel USB data

| Komponen | Peran | Pin ESP32 |
|---|---|---|
| Potensiometer (wiper) | Simulasi suhu (`temp_c`) via ADC1 | GPIO34 (kaki luar → 3V3 & GND) |
| Push button | Simulasi sensor pintu (`door`) | GPIO27 → GND (`INPUT_PULLUP`, aktif LOW) |
| LED + resistor | Aktuator / indikator bahaya (`LED=1/0`) | GPIO25 → resistor → LED → GND |

> Detail wiring/pengujian lengkap: [PANDUAN_MIGRASI_HARDWARE_ESP32.md](PANDUAN_MIGRASI_HARDWARE_ESP32.md). Dokumen ini adalah urutan kerja ringkasnya.

---

## Fase 0 – Persiapan (sekali)
- [ ] Install VS Code + PlatformIO + Wokwi, Python 3, Mosquitto, Wireshark.
- [ ] `pip install` dependensi script (paho-mqtt, matplotlib, dll.).
- [ ] Driver USB-UART ESP32 (CP210x/CH340) terpasang; port COM terdeteksi.
- [ ] Baca modul: `Modul Proyek - Workshop Mikroprosessor.pdf`.

## Fase 1 – Simulasi software (Wokwi)
1. `cd PROJECT\firmware` → `pio run -e esp32_sim`
2. `F1` → **Wokwi: Start Simulator** (`diagram.json` sudah berisi pot, button, LED).
3. Verifikasi: putar pot → `temp_c` berubah; tekan button → `door=1`; `LED=1/0` menyalakan LED.
4. Uji perintah serial: `STATUS`, `PING`, `INTERVAL=1000`, `FAULT_NET=1/0`, `REBOOT`.
- **Output:** screenshot Wokwi, `test_results/wokwi_live_*`.

## Fase 2 – Wiring hardware fisik
1. Rakit sesuai tabel di atas (ESP32 **tidak dicolok USB** saat merakit).
2. Cek: 3V3–GND tidak short, polaritas LED benar, resistor terpasang, pot ke **3V3 (bukan 5V)**.
3. Colok USB; uji cepat tanpa jaringan (Serial Monitor 115200): putar pot, tekan button, `LED=1`.
- **Output:** foto rangkaian → `test_results/`.

## Fase 3 – Server & keamanan (laptop)
1. Laptop & ESP32 di Wi-Fi **2,4 GHz** yang sama; catat IPv4 (`ipconfig`).
2. Isi environment variable password broker `MQTT_NODE_PASSWORD`, `MQTT_OPERATOR_PASSWORD`, dan `MQTT_GUEST_PASSWORD` seperti dijelaskan di `server/README.md`.
3. `python PROJECT\server\setup_server.py --ip <IP_LAPTOP>` (sertifikat dengan SAN).
4. Jalankan broker: `mosquitto.exe -v -c PROJECT\server\mosquitto_project.conf`; izinkan firewall (Private).
5. Edit `firmware/include/config.h`: SSID, password, `MQTT_HOST`, user/password MQTT, kredensial OTA, `ROOT_CA`.

## Fase 4 – Flash & uji fungsi
1. **Plain (1883):** `pio run -e esp32_hw_plain -t upload` → capture Wireshark `tcp.port == 1883` → `captures/hw_plain_1883.pcapng`.
2. **TLS (8883):** `pio run -e esp32_hw_tls -t upload` → capture `tcp.port == 8883` → `captures/hw_tls_8883.pcapng`.
3. Monitor: `python PROJECT\scripts\recovery_monitor.py --host 127.0.0.1 --port 8883 --tls --cafile PROJECT\server\certs\ca.crt --username ama_operator --output PROJECT\logs\hw_tls_baseline.csv` (password dibaca dari environment variable `MQTT_OPERATOR_PASSWORD`).
4. Uji dua arah: `SERVER01 LED=1`, `LED=0`, `PING` → LED fisik bereaksi, `ack_rtt_ms` tercatat.
- **Kriteria lulus:** telemetri pot & button terbaca di monitor; LED merespons perintah; payload TLS tidak terbaca di Wireshark.

## Fase 5 – Web OTA
Akses `http://<IP_ESP32>/` → tanpa login = 401 → login sah → upload file invalid (gagal, firmware lama aman) → upload `.bin` versi baru (`1.0.1-tls`) → ESP32 reboot, `boot_count` naik, `INTERVAL` tetap.

## Fase 6 – Data lapangan
| Pengujian | Rincian | Output |
|---|---|---|
| Jarak/RSSI | dekat ±1–2 m, sedang ±5 m (1 tembok), jauh ±10 m; ≥50 paket tiap posisi | `logs/hw_near|middle|far.csv` |
| Interval | `INTERVAL=500/1000/2000`, ≥50 paket | log + catatan `free_heap` |
| Fault: broker mati 30–60 s | putar pot/tekan button saat putus | `buffered`, `Flush duration` |
| Fault: Wi-Fi/AP mati 45–60 s | amati backoff 1→2→4 s | Wi-Fi vs MQTT recovery |
| Fault: cabut daya | tunggu >30–45 s → Last Will `offline` | `boot_count`, NVS |
| CA rusak & ACL | ubah 1 karakter `ROOT_CA` (sementara), `test_security_suite.py` | `security_test_report.txt` |

Analisis: `python PROJECT\scripts\analyze_results.py PROJECT\logs\hw_near.csv --output-prefix PROJECT\test_results\hw_near` (ulangi untuk middle/far).

## Fase 7 – Dokumentasi & demo
- [ ] Lengkapi `docs/DEFECT_AND_FAULT_LOG.md` & `DESIGN_REVIEW_DAN_POIN_9.md`.
- [ ] Checklist bukti: `logs/`, `captures/`, `test_results/` (grafik, screenshot Wireshark & OTA, foto rangkaian).
- [ ] Latihan demo: pot → suhu, button → pintu, LED via perintah, fault recovery, OTA.
- [ ] Kembalikan `ROOT_CA` yang benar dan password OTA kuat sebelum demo.
