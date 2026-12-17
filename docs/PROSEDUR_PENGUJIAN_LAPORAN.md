# Prosedur Pengambilan Data Laporan (Sesuai Modul Proyek v4)

Urutan mengikuti **Tahap 1–5** pada `Modul_Proyek_Ruang_Server_Final_v4.docx` dan **10 butir pengujian** di tabel Pengujian. Semua perintah dijalankan dari root workspace:
`D:\Kuliah\Semester 7\Workshop Aplikasi Mikroprosesor dan Antar Muka`

**Aturan umum:** simpan semua log (termasuk yang gagal), beri nama file jelas, ambil screenshot/foto sebagai bukti, dan isi kolom "Hasil Aktual" di tabel modul.

Sebelum setup broker, isi environment variable `MQTT_NODE_PASSWORD`, `MQTT_OPERATOR_PASSWORD`, dan `MQTT_GUEST_PASSWORD` seperti dijelaskan di README utama. Jalankan setup dan skrip pengujian dari PowerShell yang sama atau isi kembali variable di terminal baru.

---

## Tahap 0 — Pindah ke mode TLS (target utama modul)
Saat ini sketch masih mode **plain 1883**. Modul menetapkan TLS 8883 sebagai mode utama.
1. `python PROJECT\server\setup_server.py --ip <IPv4_LAPTOP>` (SAN harus memuat IP laptop **saat ini**; IP terakhir di serial: `172.20.10.4`, pastikan sama dengan `ipconfig` dan `MQTT_HOST`).
2. Tempel `PROJECT\server\certs\root_ca_snippet.h` (isi `ca.crt`) ke `ROOT_CA` di `config.h`.
3. Di `ServerNode.ino`: `USE_MQTT_TLS 1`, `FIRMWARE_VERSION "1.0.0-tls"`. Upload.
4. Jalankan broker: `mosquitto.exe -v -c PROJECT\server\mosquitto_project.conf` (simpan outputnya, lihat Tahap 3).
5. Serial harus: `LittleFS mounted successfully` → `Wi-Fi connected IP=` → `MQTT online` → `PUBLISH live`. Catat IP ESP32.

📸 Bukti: screenshot Serial Monitor, foto rangkaian, `ipconfig`.

---

## Tahap 1 (Butir 1) — Akuisisi & End-to-End Telemetry
Pastikan environment variable `MQTT_OPERATOR_PASSWORD` sudah diisi sesuai bagian setup broker di README utama, lalu jalankan:
```powershell
python PROJECT\scripts\recovery_monitor.py --host 127.0.0.1 --port 8883 --tls --cafile PROJECT\server\certs\ca.crt --username ama_operator --output PROJECT\logs\hw_tls_baseline.csv
```
- Putar potensiometer (min→max) dan tekan button beberapa kali (tahan >2 dtk).
- Verifikasi: 12 field JSON, `seq` berurutan, `temp_c` 15–45, `door` 0/1, `status` OK/WARN/ALARM.
- 📸/📁 `logs\hw_tls_baseline.csv`, screenshot monitor.

## Tahap 2 (Butir 8) — Web OTA
1. Browser `http://<IP_ESP32>/` → **Cancel/password salah** → bukti `401`.
2. Login benar → upload file `.txt` → bukti **UPDATE FAILED**, firmware lama tetap jalan.
3. Ubah `FIRMWARE_VERSION` → `"1.0.1-tls"` → **Sketch → Export Compiled Binary** → upload `.bin` lewat halaman OTA (jangan cabut daya).
4. Bukti **UPDATE OK; ESP32 akan restart**; Serial/monitor menunjukkan versi `1.0.1-tls` dan `boot_count` naik.
- 📸 halaman login, 401, UPDATE FAILED, UPDATE OK, serial versi baru.

## Tahap 3 (Butir 5 & 6) — Keamanan: Plain vs TLS, CA Invalid, Auth, ACL
1. **Plain 1883:** flash `USE_MQTT_TLS 0` → Wireshark adapter Wi-Fi, filter `tcp.port == 1883`, ≥20–50 paket → JSON terbaca → simpan `captures\hw_plain_1883.pcapng` + screenshot.
2. **TLS 8883:** flash kembali TLS → filter `tcp.port == 8883` → tunjukkan Client Hello/Server Hello/Certificate lalu `Application Data` (tak terbaca) → `captures\hw_tls_8883.pcapng` + screenshot.
3. **CA invalid:** ubah 1 karakter `ROOT_CA`, upload → serial: `MQTT failed` (handshake gagal) → simpan log → kembalikan CA valid & upload ulang.
4. **Auth salah & ACL:**
   ```powershell
   python PROJECT\scripts\test_security_suite.py
   ```
   Hasil: password salah → `Not authorized`; `guest_user` publish ke `.../telemetry` & `ama_node` publish ke `.../command` → `Denied PUBLISH rc=135` (screenshot log Mosquitto). Laporan: `test_results\security_test_report.txt`.

## Tahap 4 (Butir 7) — Fault Injection & Recovery
Untuk **tiap** gangguan catat **5 parameter**: waktu mulai gangguan · waktu deteksi · respons sistem · jumlah data terdampak · waktu pemulihan. Simpan log awal (jangan dihapus).

| # | Gangguan | Langkah | Bukti yang dicatat |
|---|---|---|---|
| 1 | Broker mati 45–60 dtk | `Ctrl+C` Mosquitto; putar pot & tekan button; nyalakan lagi | Backoff 1→2→4→8→16→30 s, `BUFFER stored seq=`, `MQTT online (recovery_ms=)`, `BUFFER flushed count= remaining=0`, **tanpa sequence gap** di CSV |
| 2 | AP/hotspot mati 60 dtk | Matikan hotspot; hidupkan lagi | Backoff Wi-Fi, buffering, recovery Wi-Fi vs MQTT, durasi flush |
| 3 | Cabut daya/EN | Kirim `INTERVAL=1000` via MQTT dulu → cabut daya, tunggu >30 dtk | Last Will `offline` di topik status; setelah nyala: `boot_count` naik, interval tetap 1000 ms (NVS) |

> Catatan: pada log serial Anda tadi sudah terjadi `MQTT failed code=-2 → backoff 2000/4000 → online (recovery_ms=6303) → flushed count=155` — itu bukti awal yang sebaiknya **disimpan** (bandingkan dengan percobaan resmi).

## Tahap 5 — Kendali, Integritas, Kinerja, 30 Menit
**a. Kendali dua arah (Butir 2)** — dari terminal `recovery_monitor.py` atau dashboard:
`SERVER01 LED=1`, `LED=0`, `INTERVAL=1000`, `PING`, `FLUSH`
→ LED GPIO25 berubah, ACK (`OK`/`PONG`/`ACCEPTED`) di `.../ack`, `ack_rtt_ms` & jitter tercatat. (Setelah `LED=1/0` LED terkunci manual; kirim `LED=AUTO` agar kembali mengikuti button.)

**b. Packet integrity (Butir 3)**
```powershell
python PROJECT\scripts\test_packet_integrity.py
```
→ kategori: normal, duplicate_seq, out_of_order, sequence_gap, malformed_json, schema_error, telemetry:reboot. Laporan di `test_results\packet_integrity_report.txt`.

**c. Kinerja jaringan (Butir 4)** — ≥50–100 sampel per skenario:

| Variasi | Skenario | File log |
|---|---|---|
| Jarak | Dekat ±1–2 m (LOS) | `logs\hw_near.csv` |
| Jarak | Sedang ±5 m (1 dinding) | `logs\hw_middle.csv` |
| Jarak | Jauh ±10 m | `logs\hw_far.csv` |
| Interval | `INTERVAL=500` / `1000` / `2000` | `logs\hw_int500.csv`, `hw_int1000.csv`, `hw_int2000.csv` |

```powershell
python PROJECT\scripts\analyze_results.py PROJECT\logs\hw_near.csv --output-prefix PROJECT\test_results\hw_near
```
(ulangi untuk semua file) → RSSI avg, msg/s, loss %, ACK RTT, jitter, free_heap + grafik PNG. Foto posisi pengukuran.

**d. Live dashboard:** `python PROJECT\scripts\web_dashboard.py` (port TLS 8883, akun `ama_operator`) → `http://127.0.0.1:8050`; screenshot saat pot/button/LED digerakkan.

**e. Integration test 30 menit (Butir 9)** — jalankan monitor kontinu ≥30 menit; cek `free_heap` stabil dan 0 sequence gap; catat semua defect di `docs\DEFECT_AND_FAULT_LOG.md` (bukti before & after).

**f. Repeatability (Butir 10)** — minta rekan kelompok lain mengulang 1 skenario (mis. jarak dekat) dengan dokumen ini; simpan hasil & bandingkan metriknya.

---

## Checklist bukti laporan
- `logs\`: `hw_tls_baseline.csv`, `hw_near/middle/far.csv`, `hw_int500/1000/2000.csv`, log serial backoff & OTA, log Mosquitto
- `captures\`: `hw_plain_1883.pcapng`, `hw_tls_8883.pcapng`
- `test_results\`: `security_test_report.txt`, `packet_integrity_report.txt`, ringkasan `*_summary.txt`, grafik `*_telemetry.png`
- Screenshot: OTA (401/FAILED/OK), Wireshark, Mosquitto `Denied PUBLISH rc=135`, dashboard, Serial Monitor
- Foto: rangkaian & 3 posisi jarak
- Tabel Pengujian (10 butir) dengan kolom **Hasil Aktual** terisi
