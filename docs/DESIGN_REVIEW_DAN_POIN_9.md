# Design Review (Minggu 14) & Matriks Pertahanan Teknis (Poin 9)

**Judul Proyek:** Implementasi Node Telemetri Ruang Server Terenkripsi (MQTT over TLS) dengan Topic ACL, Store-and-Forward, dan Web OTA Berbasis ESP32  
**Mata Kuliah:** Workshop Aplikasi Mikroprosesor dan Antarmuka — Teknik Telekomunikasi PENS (Semester 7)

---

## 1. Masalah Terukur & Batas Sistem

Pemantauan kondisi ruang server (suhu rak dan status pintu) melalui jaringan Wi-Fi rawan mengalami tiga masalah utama: (1) kebocoran payload telemetri dan kredensial jika dikirim sebagai *plain text* melalui MQTT standar (port `1883`), (2) injeksi perintah atau data palsu dari klien tidak berwenang jika tidak ada kontrol akses per topik, dan (3) kehilangan data sensor serta *hang* pada mikrokontroler ketika Wi-Fi atau broker terputus sementara.

**Batas sistem yang diuji:**
- Satu node ESP32 DevKit (`SERVER01`) mengakuisisi simulasi suhu dari potensiometer (`GPIO34`, ADC1 12-bit → `15.00–45.00 °C`), status pintu dari *push button* (`GPIO27`, `INPUT_PULLUP`), dan mengendalikan indikator bahaya LED (`GPIO25`) secara non-blocking (`millis()`).
- Komunikasi berjalan dua arah ke broker Mosquitto melalui MQTT over TLS (`8883`, validasi `ROOT_CA` tanpa `setInsecure()`) dengan pembanding MQTT Plain (`1883`).
- Pengujian mencakup validasi keamanan (TLS, CA invalid, autentikasi, Topic ACL), ketahanan offline (*exponential backoff* `1s → 30s` + *store-and-forward* LittleFS `/telemetry.log` maks `64 KB` + NVS `Preferences`), pemeliharaan Web OTA terautentikasi, dan pengukuran metrik jaringan.

---

## 2. Arsitektur End-to-End

```mermaid
flowchart LR
  S["Data Source<br/>Potensiometer (GPIO34: Suhu)<br/>Push Button (GPIO27: Pintu)"] --> N["ESP32 Node (SERVER01)<br/>- Sampling millis()<br/>- Preferences (NVS: interval, boots)<br/>- LittleFS Store-and-Forward (64 KB)<br/>- Exponential Backoff (1s..30s)<br/>- WiFiClientSecure (ROOT_CA)<br/>- Web OTA (Port 80 + Basic Auth)"]
  N -->|"MQTT Publish QoS 0<br/>TLS 8883 / Plain 1883"| B["Mosquitto Broker<br/>- allow_anonymous false<br/>- passwd.txt & mosquitto_acl.txt<br/>- Retained status & Last Will"]
  B -->|"Subscribe QoS 1<br/>telemetry, status, ack"| M["Python Recovery Monitor<br/>(recovery_monitor.py)<br/>- Validasi schema & rentang<br/>- Deteksi sequence gap<br/>- Hitung ACK RTT & log CSV"]
  M -->|"CSV"| A["Analyzer & Grafik<br/>(analyze_results.py)"]
  M -->|"Command QoS 1<br/>LED=1/0, INTERVAL, PING, FLUSH"| B
  B -->|"Topic command"| N
  N -->|"GPIO25 (LED Alarm) + Topic ack"| B
```

---

## 3. Desain Paket, Skema JSON, dan Aturan Validasi

### A. Topic Hierarchy (`pens/ama/resilient/SERVER01/...`)

| Topik | Arah | Retain | QoS | Fungsi |
|---|---|---|---|---|
| `pens/ama/resilient/SERVER01/telemetry` | Node → Broker → Monitor | `false` | `0` (PubSubClient) | Data sensor periodik |
| `pens/ama/resilient/SERVER01/status` | Node/Broker → Monitor | `true` | `0` | Status `"online"` saat connect, `"offline"` via Last Will, dan JSON health tiap `10 s` |
| `pens/ama/resilient/SERVER01/command` | Monitor → Broker → Node | `false` | `1` | Perintah dua arah (`LED=1`, `LED=0`, `INTERVAL=500..60000`, `PING`, `FLUSH`) |
| `pens/ama/resilient/SERVER01/ack` | Node → Broker → Monitor | `false` | `0` | Konfirmasi eksekusi command beserta `status` |

### B. Contoh Payload Aktual

1. **Telemetry (`.../telemetry`):**
   ```json
   {
     "node": "SERVER01",
     "seq": 101,
     "uptime_ms": 215442,
     "boot_count": 2,
     "pot_adc": 2048,
     "temp_c": 30.00,
     "door": 0,
     "led": 0,
     "rssi": -55,
     "free_heap": 210000,
     "status": "OK",
     "err": "NONE"
   }
   ```
2. **Health Status (`.../status`, retained):**
   ```json
   {
     "node": "SERVER01",
     "state": "online",
     "uptime_ms": 220000,
     "boot_count": 2,
     "buffered": 0,
     "dropped": 0,
     "sample_interval_ms": 1000,
     "rssi": -55,
     "tls": 1,
     "version": "1.0.0-tls"
   }
   ```
   *(Last Will saat koneksi putus mendadak: payload string `"offline"` dengan `retain=true`.)*
3. **Acknowledgement (`.../ack`):**
   ```json
   {
     "node": "SERVER01",
     "command": "LED=0",
     "status": "OK",
     "uptime_ms": 166859,
     "buffered": 0,
     "version": "1.0.0-sim"
   }
   ```
   *(Status ACK validasi command: `OK`, `PONG`, `ACCEPTED`, `OUT_OF_RANGE`, `UNKNOWN_COMMAND`.)*

### C. Validasi Integritas pada Receiver (`recovery_monitor.py`)
- **Kelengkapan schema:** Wajib memuat 12 field (`node`, `seq`, `uptime_ms`, `boot_count`, `pot_adc`, `temp_c`, `door`, `led`, `rssi`, `free_heap`, `status`, `err`).
- **Validasi rentang & nilai:** `seq >= 1`, `boot_count >= 1`, `0 <= pot_adc <= 4095`, `10.0 <= temp_c <= 60.0`, `door, led ∈ {0, 1}`, `status ∈ {OK, WARN, ALARM}`, dan `err` string non-kosong (`NONE` atau kode error dipisahkan `|`, mis. `OVER_TEMP|DOOR_OPEN`). Payload tidak memenuhi dicatat sebagai `schema_error:<alasan>`, dan JSON rusak dicatat sebagai `malformed_json`.
- **Deteksi kontinuitas:** Membandingkan `seq` dan `boot_count`: `seq == prev_seq` dicatat `duplicate_seq:<seq>`, `seq < prev_seq` saat `boot_count` sama dicatat `out_of_order:<sebelum>-><sesudah>`, `seq > prev_seq + 1` dicatat `sequence_gap:<sebelum>-><sesudah>`, dan `boot_count > prev_boot` dengan `seq == 1` dicatat `telemetry:reboot`.

---

## 4. Topologi, Protokol, dan Parameter Kritis

| Parameter | Nilai / Konfigurasi | Lokasi Pengaturan |
|---|---|---|
| Topologi | Star (ESP32 STA → Access Point → Laptop Broker/Monitor) | `config.h`, `mosquitto_project.conf` |
| Port Layanan | `8883` (MQTT TLS v1.2/1.3), `1883` (MQTT Plain pembanding), `80` (Web OTA) | `platformio.ini`, `mosquitto_project.conf` |
| Interval Sampling | Default `2000 ms`, dapat diubah dinamis `500–60000 ms` (disimpan di NVS) | `main.cpp` (`sampleIntervalMs`, NVS `"ama"`) |
| Keep-Alive MQTT | `30 s` | `main.cpp` (`mqttClient.setKeepAlive(30)`) |
| Akun & Topic ACL | `ama_node` (write `telemetry/status/ack`, read `command`), `ama_operator` (readwrite `pens/ama/#`), `guest_user` (read `pens/ama/public/#`) | `mosquitto_acl.txt`, `passwd.txt` |
| Offline Buffering | LittleFS `/telemetry.log`, batas `64 KB` (`65536` byte), rotasi ½ file lama jika penuh | `main.cpp` (`MAX_BUFFER_BYTES`) |
| Partisi Flash Hardware | `min_spiffs.csv` (2 slot OTA 1.9 MB + 190 KB LittleFS) | `platformio.ini` |

---

## 5. Test Plan: Indikator Performa & Fault Injection

### A. Indikator Performa (7 Metrik)
1. **ACK Round-Trip Time (`ack_rtt_ms`)** dan **Jitter** (selisih absolut berurutan) pada `LED=1/0` dan `PING`.
2. **Message Rate (`msg/s`)** pada variasi interval (`500`, `1000`, `2000 ms`).
3. **Sequence Gap / Packet Loss (%)** selama operasi normal dan setelah pemulihan gangguan.
4. **RSSI rata-rata (`dBm`)** pada 3 jarak/penghalang berbeda (dekat, sedang, jauh).
5. **Recovery Time (`ms`)** terpisah: `Wi-Fi recovery`, `MQTT recovery`, dan `Flush duration`.
6. **Buffer Usage & Dropped Events** (`buffered`, `dropped`, `free_heap`).
7. **Overhead Jaringan (Byte & Jumlah Paket)** pada capture Wireshark port `1883` vs `8883`.

### B. Skenario Fault Injection (6 Skenario)
1. **Broker mati (30–60 detik):** Hentikan Mosquitto saat node aktif → verifikasi `BUFFER stored` & `flushBuffer()` berurutan tanpa hilang `seq`.
2. **Wi-Fi / AP mati (45–60 detik):** Matikan hotspot/AP → verifikasi *exponential backoff* (`1s → 2s → 4s → 8s → 16s → 30s`), tidak *hang*, dan recovery otomatis.
3. **Reset / Cabut Daya Node:** Verifikasi `Last Will` (`"offline"`), `boot_count` bertambah, dan `INTERVAL` tetap tersimpan di NVS `Preferences`.
4. **Sertifikat CA Invalid:** Ubah 1 karakter `ROOT_CA` / pakai `ca_invalid.crt` → verifikasi TLS handshake gagal.
5. **Pelanggaran Autentikasi & Topic ACL:** Uji password salah & publish `guest_user`/`ama_node` ke topik terlarang → verifikasi penolakan broker.
6. **Web OTA Gagal & Sukses:** Uji akses tanpa login (ditolak 401), unggah file non-`.bin` (`UPDATE FAILED`), dan unggah `.bin` valid (`UPDATE OK`).

---

## 6. Matriks Pertahanan Teknis (Poin 9)

Tabel berikut menjawab seluruh elemen **Poin 9** (*"Pertahankan alasan pemilihan format data, protokol, interval, topologi, mekanisme retry, buffer, dan keamanan dengan mengacu pada hasil pengujian"*), memisahkan bukti yang sudah terverifikasi di tahap software dan bukti lapangan yang diambil saat uji hardware fisik.

| Elemen Poin 9 | Keputusan Desain | Alternatif Pembanding | Bukti Aktual (Terverifikasi di Tahap Software) | Data Tambahan Saat Uji Hardware Fisik |
|---|---|---|---|---|
| **1. Format Data** | JSON terstruktur (~160–240 byte per pesan telemetri) | CSV / Framed text (`M1_format_compare.py`) | Payload self-describing memuat 12 field (termasuk `status` & `err`) dengan validasi tipe/rentang otomatis (`Schema error: 0` pada `recovery_monitor.py`). | Bandingkan ukuran byte dari `M1_format_compare.py` untuk mengkuantifikasi trade-off overhead JSON vs keterbacaan. |
| **2. Protokol** | MQTT over TLS (`8883`) dengan Last Will, retained status, dan command QoS 1 | MQTT Plain (`1883`) & pola HTTP polling (`Modul 4`) | Capture Wireshark loopback (`sim_tls_node.py`): **10 publish Plain = 39 paket** (238–241 B/publish, JSON & kredensial terbaca *plain text*); **10 publish TLS = 49 paket** (overhead +10 paket hanya 1× saat handshake TLSv1.3 `Client Hello` 561 B + `Server Hello` 2487 B + `Change Cipher Spec` 124 B), lalu koneksi persistent dan payload terenkripsi `TLS_AES_256_GCM_SHA384`. Command `LED=1/0` via broker ke Wokwi mendapat ACK tanpa polling dengan RTT **808,29 ms** dan **442,13 ms**. | Ulangi capture Wireshark di WLAN nyata (`esp32_hw_plain` vs `esp32_hw_tls`) + ukur RTT/loss pada variasi jarak. |
| **3. Interval** | Default `2000 ms`, dapat diatur dinamis `500–60000 ms` via command & disimpan NVS | Interval cepat `500 ms` vs `1000 ms` vs `2000 ms` | Uji perubahan runtime `INTERVAL=1000` di Wokwi berhasil (`ACK status=OK`) dan tetap bertahan setelah `REBOOT` karena disimpan di `Preferences`. Uji `sim_tls_node.py` pada `200 ms` (6 paket) terpantau rata-rata `4,981 msg/s` dengan `0 sequence gap`. | Uji kestabilan 50–100 paket pada `500 ms`, `1000 ms`, dan `2000 ms` di ESP32 fisik (amati `free_heap` & jitter TLS). |
| **4. Topologi** | Star (ESP32 STA → AP → Mosquitto Server → Python Monitor) | Penempatan node dekat vs sedang vs jauh dari AP | Pada jaringan loopback/Wokwi RSSI konstan dummy (`-55 dBm` / virtual Wi-Fi). Topologi Star memudahkan broker terpusat menegakkan ACL & retained status. | Ukur RSSI, RTT, jitter, dan loss di 3 posisi nyata (`near.csv`, `middle.csv`, `far.csv`) untuk membuktikan batas jangkauan sinyal ruang server. |
| **5. Mekanisme Retry** | State machine non-blocking + *Exponential Backoff* (`1s → 2s → 4s → 8s → 16s → 30s`) | Blocking `while (!connect)` / interval tetap | Uji `FAULT_NET=1` di Wokwi menunjukkan jeda percobaan reconnect meningkat bertahap `1000 → 2000 → 4000 → 8000 → 16000 → 30000 ms`, `recovery_ms = 24605` saat dipulihkan, dan pembacaan sensor tetap berjalan. | Ukur `Wi-Fi recovery time` dan `MQTT recovery time` terpisah saat AP dimatikan 60 detik pada hardware fisik. |
| **6. Buffer** | *Store-and-Forward* LittleFS (`/telemetry.log`, batas `64 KB` dengan rotasi) | Tanpa buffer (data langsung hilang saat offline) | Uji `FAULT_NET=1` → `FAULT_NET=0` di Wokwi: **12 pesan** (`seq=89..100`) disimpan ke LittleFS (`BUFFER stored total_buffered=12`), lalu seluruhnya terkirim ulang berurutan setelah online (`BUFFER flushed count=12 duration_ms=493 remaining=0`, `0 data hilang`). | Uji pemutusan broker Mosquitto 45–60 dtk dan pencabutan AP pada hardware fisik serta catat `Flush duration` di `recovery_log.csv`. |
| **7. Keamanan & Maintenance** | Auth `passwd.txt` + Topic ACL + TLS (`ROOT_CA`, tanpa `setInsecure()`) + Web OTA Basic Auth + `min_spiffs.csv` | Tanpa auth/TLS atau pakai `setInsecure()` | `test_security_suite.py` **5/5 PASS**: (1) TLS valid diterima, (2) `ca_invalid.crt` gagal handshake (`CERTIFICATE_VERIFY_FAILED`), (3) password salah ditolak (`Not authorized`), (4) `guest_user` ke `/telemetry` ditolak broker (`Denied PUBLISH rc135`), (5) `ama_node` ke `/command` ditolak broker (`Denied PUBLISH rc135`). | Uji CA rusak 1 karakter langsung di `esp32_hw_tls`, serta uji Web OTA via browser (`http://<IP>/`: tanpa login ditolak 401, file invalid `UPDATE FAILED`, `.bin` valid `UPDATE OK` + restart mandiri). Catatan produksi: Basic Auth pada Web OTA wajib dibungkus HTTPS. |

---

## 7. Checklist Design Review (Minggu 14) & Pembagian Tugas

| No. | Butir Pengujian | Status Saat Ini | Bukti / Catatan |
|---|---|---|---|
| 1 | Masalah terukur | Siap | Bagian 1 dokumen ini |
| 2 | Arsitektur lengkap | Siap | Bagian 2 dokumen ini |
| 3 | Packet/schema | Siap | Bagian 3 dokumen ini (`Schema error: 0` teruji) |
| 4 | Topologi dan protocol | Siap | Bagian 4 dokumen ini |
| 5 | Vertical slice | Lulus (Software) | Wokwi ESP32 ↔ `test.mosquitto.org` ↔ `recovery_monitor.py` (`LED=1/0` + `ACK RTT`) |
| 6 | Test plan | Siap | Bagian 5 dokumen ini (7 metrik, 6 fault injection) |
| 7 | Pembagian tugas | Siap diisi kelompok | Lengkapi tabel PIC di bawah sebelum presentasi Design Review |

### Template Pembagian Tugas (PIC Subsistem)

| Subsistem | Tanggung Jawab Utama | Nama / NRP PIC |
|---|---|---|
| Firmware & Hardware Node | Wiring ESP32, `config.h`, `main.cpp`, flashing, pengujian Web OTA | *(isi nama)* |
| Broker, Keamanan & Packet Capture | Setup Mosquitto TLS/ACL, `setup_server.py`, capture Wireshark 1883 vs 8883 | *(isi nama)* |
| Monitor, Analisis & Fault Injection | Menjalankan `recovery_monitor.py`, `analyze_results.py`, pengujian jarak/interval/gangguan | *(isi nama)* |
| Dokumentasi & Laporan | Pengumpulan folder bukti, pengisian tabel pengujian, penyusunan slide Poin 9 | *(isi nama)* |
