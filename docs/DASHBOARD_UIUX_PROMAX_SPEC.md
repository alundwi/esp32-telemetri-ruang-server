# Rancangan UI/UX Pro Max — Server Room Mission-Control Dashboard (`web_dashboard.py`)

Dokumen ini adalah **spesifikasi desain UI/UX** untuk memenuhi **Minggu 17 Poin 7**:
> *"Demonstrasikan sistem final dari data source sampai dashboard serta command kembali tanpa mengandalkan data rekaman."*

**Status:** **DIIMPLEMENTASIKAN** pada [web_dashboard.py](file:///d:/Kuliah/Semester%207/Workshop%20Aplikasi%20Mikroprosesor%20dan%20Antar%20Muka/PROJECT/scripts/web_dashboard.py) dan [dashboard_ui.html](file:///d:/Kuliah/Semester%207/Workshop%20Aplikasi%20Mikroprosesor%20dan%20Antar%20Muka/PROJECT/scripts/dashboard_ui.html).

### Cara Menjalankan Live Dashboard
1. **Mode Wokwi (`test.mosquitto.org` Plain `1883`):**
   ```powershell
   python PROJECT\scripts\web_dashboard.py --host test.mosquitto.org --port 1883 --output PROJECT\logs\wokwi_dashboard.csv
   ```
2. **Mode Mosquitto Lokal TLS + Topic ACL (`127.0.0.1:8883`):**
   Pastikan environment variable `MQTT_OPERATOR_PASSWORD` sudah diisi seperti pada [panduan broker](../server/README.md).
   ```powershell
   python PROJECT\scripts\web_dashboard.py --host 127.0.0.1 --port 8883 --tls --cafile PROJECT\server\certs\ca.crt --username ama_operator --output PROJECT\logs\tls_dashboard.csv
   ```
   Lalu buka browser ke `http://127.0.0.1:8050`.

---

## 1. Tujuan & Persona Pengguna

- **Persona Utama (Demo Sidang Minggu 17 & Operator Ruang Server):** Dosen penguji (Pak Widi) dan operator tim yang memantau kondisi ruang server (`SERVER01`) secara *real-time* di layar proyektor atau laptop selama 5–10 menit demo live + fault injection.
- **Kriteria Sukses UI/UX:**
  1. Dalam **< 2 detik**, penguji bisa melihat: koneksi node (`ONLINE` / `OFFLINE (LWT)`), mode keamanan (`TLSv1.3 :8883` vs `Plain :1883`), suhu ruang server, status pintu rak, kekuatan sinyal Wi-Fi (`RSSI`), dan status antrean buffer LittleFS.
  2. Demonstrasi **command dua arah** (klik tombol `LED ALARM ON/OFF`, ubah `INTERVAL`, `PING`, `FLUSH`) terasa instan dan membuktikan **ACK + RTT (ms)** langsung di sebelah tombol kendali.
  3. Anomali (pintu terbuka, suhu tinggi, buffer terisi saat jaringan putus, atau `duplicate_seq`/`sequence_gap`/`malformed_json` saat pengujian) langsung menonjol secara visual tanpa menebak-nebak isi log teks terminal.
  4. **100% Offline-First (Zero CDN):** Semua CSS, SVG icon, dan HTML5 Canvas chart dibundel langsung dalam satu script Python (`PROJECT/scripts/web_dashboard.py`) sehingga tetap jalan sempurna di jaringan lab tertutup tanpa akses internet.

---

## 2. Sistem Visual, Tema, Palet Warna, & Tipografi

### A. Dual-Theme Support (1-Klik Switch di Header)
1. **Default — Deep NOC Dark Mode:** Cocok untuk nuansa *mission-control* ruang server dan keterbacaan kontras tinggi pada grafik warna cyan/emerald.
   - Canvas Background: `#090D16` (deep obsidian slate)
   - Elevated Card Surface: `#111827` dengan radial subtle gradient top-left dan border tipis `rgba(148, 163, 184, 0.14)`
   - Recessed Surface (log table / JSON viewer): `#060A11`
   - Primary Text: `#F8FAFC`, Secondary Text: `#94A3B8`, Muted: `#64748B`
2. **High-Contrast Daylight Mode (Toggle `☀️ Light / 🌙 Dark`):** Khusus jika ruang presentasi sangat terang / proyektor wash-out.
   - Canvas Background: `#F1F5F9`, Card Surface: `#FFFFFF`, Border: `#CBD5E1`, Text: `#0F172A`.

### B. Palet Semantik Ketat (Anti-Visual Noise)
- **Emerald (`#10B981`):** `ONLINE`, status suhu `OK`, TLS terverifikasi, `ACK OK`, 0 packet anomaly.
- **Cyan (`#06B6D4`):** Aliran data telemetri live, grafik suhu/RSSI, tombol aktif terpilih.
- **Amber (`#F59E0B`):** `WARN` (suhu `32.0–37.9 °C`), mode `Plain :1883`, `LittleFS Buffering > 0`, `sequence_gap` / `duplicate_seq`.
- **Rose (`#F43F5E`):** `ALARM` (suhu `≥ 38.0 °C`), **Pintu Terbuka (`door=1`)**, `OFFLINE (Last Will)`, `malformed_json` / `schema_error`.

### C. Tipografi & Micro-Precision
- **UI Sans:** `'Inter', 'Segoe UI', system-ui, sans-serif` — judul kartu ringkas uppercase tracking `0.06em` ukuran `11px–12px`.
- **Telemetry Numeric & Code:** `'JetBrains Mono', 'Cascadia Code', 'Consolas', monospace` dengan `font-variant-numeric: tabular-nums` pada **seluruh angka sensor, sequence, RTT, heap, dan timestamp** supaya layout tidak bergeser ketika nilai berubah tiap `500–2000 ms`.

---

## 3. Arsitektur Layout (Bento Grid 4-Zona — Fit 1 Layar 1920×1080)

```text
+---------------------------------------------------------------------------------------------+
| ZONA 1: TOP COMMAND & SECURITY BAR                                                          |
| [●] SERVER01 | [🔒 TLSv1.3 :8883] | [● ONLINE] | fw:1.0.0-tls boot:2 | CSV:ON | [⏸] [🌙/☀️] |
+---------------------------------------------------------------------------------------------+
| ZONA 2: 4 HERO KPI CARDS (Grid 4 kolom sama rata)                                           |
| +--------------------+  +--------------------+  +--------------------+  +-----------------+ |
| | SUHU RUANG SERVER  |  | PINTU RAK SERVER   |  | KUALITAS LINK & RF |  | RESILIENCE      | |
| |   29.40 °C  [OK]   |  |  [🔒] TERTUTUP     |  |   -55 dBm  [████]  |  | BUF: 0 | DRP: 0 | |
| | (Gauge 15..45 °C)  |  |  Pin GPIO27: LOW/0 |  | seq: 142 | 0.50/s  |  | Gap:0 Dup:0     | |
| | ADC: 2048 | W:32 A:38 | Last change: 0s    |  | Heap: 210 KB       |  | OOO:0 Mal:0 Sch:0| |
| +--------------------+  +--------------------+  +--------------------+  +-----------------+ |
+---------------------------------------------------------------------------------------------+
| ZONA 3: MAIN SPLIT (Kiri 8 Kolom Grafik Live | Kanan 4 Kolom Control Deck & Last ACK)       |
| +---------------------------------------------+  +----------------------------------------+ |
| | TELEMETRI & LINK REAL-TIME (Canvas 60fps)   |  | COMMAND CONTROL DECK (2-Arah MQTT)     | |
| | [Tab: Suhu & Threshold] [RSSI & ACK RTT]    |  | Indikator LED GPIO25: (● MATI / NYALA) | |
| |  45° | - - - - - - - - - ALARM 38°C - - -   |  | [ 🔥 LED ALARM ON ] [ ⭘ LED OFF ]    | |
| |  30° |      /\    /\                        |  |                                        | |
| |  15° |_____/  \__/  \_____(hover tooltip)   |  | Interval Sampling (NVS Persistent):    | |
| |      -60s        -30s          Sekarang     |  | [500ms] [1000ms] [2000ms*] [5000ms]    | |
| |  [Window: 60s | 5m]        [📷 Export PNG]  |  | Quick Action: [ 📡 PING ] [ 📤 FLUSH ]| |
| +---------------------------------------------+  +----------------------------------------+ |
|                                                  | LAST ACK & LATENCY TELEMETRY           | |
|                                                  | Cmd: LED=1 -> [OK]   RTT: 18.42 ms     | |
|                                                  | Avg RTT: 21.5 ms | Jitter: 3.2 ms      | |
+---------------------------------------------------------------------------------------------+
| ZONA 4: LIVE PACKET STREAM, INTEGRITY AUDIT & RAW JSON INSPECTOR                            |
| Filter: [All] [Telemetry] [ACK] [Status/LWT] [Anomalies (0)]        Search / Node: SERVER01 |
| Waktu     | Event          | Seq | Temp   | Door | LED | Buf | St/Err   | RTT    | Payload  |
| 23:45:12  | telemetry      | 142 | 29.40C |  0   |  1  |  0  | OK/NONE  | -      | { ... }  |
| 23:45:11  | ack            |  -  |   -    |  -   |  -  |  0  | OK       | 18.42  | {"node"… |
+---------------------------------------------------------------------------------------------+
```

---

## 4. Rincian Komponen & Micro-Interaction (UI/UX Pro Max)

1. **Zona 1 — Top Command & Security Bar (Sticky, tinggi `56px`):**
   - **Live Heartbeat Pill:** Dot hijau berdenyut lembut saat menerima pesan dalam `≤ 2.5 × interval`; otomatis berubah amber (`STALE`) jika terlambat, dan **merah (`OFFLINE - LWT`)** seketika jika Mosquitto mengirim Last Will `"offline"`.
   - **Security Posture Badge:** Menampilkan `🔒 TLSv1.3 :8883 + ACL` (emerald) atau `🔓 PLAIN :1883` (amber) sesuai argumen startup dashboard — memudahkan perbandingan saat demo *Plain vs TLS*.
   - **CSV Recording Pill:** Menampilkan path file aktif (mis. `recovery_log.csv`) beserta penghitung baris tersimpan.

2. **Zona 2 — 4 Hero KPI Cards (Responsive CSS Grid):**
   - **Kartu 1 (Suhu Ruang Server):** Gauge setengah lingkaran SVG animasi halus (`15 °C` – `45 °C`) dengan zona warna hijau (`< 32 °C`), kuning (`32–37.9 °C`), merah (`≥ 38 °C`). Nilai `temp_c` besar (`32px` monospace tabular) + nilai mentah `pot_adc`.
   - **Kartu 2 (Pintu Rak Server):** Kartu dengan *ambient border pulse* merah apabila `door == 1` (`PINTU TERBUKA` / `DOOR_OPEN`), atau tenang emerald apabila `door == 0` (`TERTUTUP`).
   - **Kartu 3 (Kualitas Link & RF):** Nilai `rssi` dalam `dBm` disertai 4 batang sinyal visual + label mutu (`Sangat Baik` / `Cukup` / `Lemah`), `seq` terakhir, throughput aktual `msg/s`, dan `free_heap` untuk memantau tidak adanya kebocoran memori selama 30 menit uji.
   - **Kartu 4 (Resilience & Packet Integrity):** Menampilkan `buffered` (LittleFS) dan `dropped`, ditambah **5 micro-pill penghitung integritas paket** (`Gap`, `Dup`, `OOO`, `Malformed`, `Schema Err`). Saat bernilai `0` tetap redup tenang; begitu ada angka `> 0` (misal saat fault injection atau demo integrity test), pill menyala kontras sehingga mudah ditunjukkan ke penguji.

3. **Zona 3 Kiri — Real-Time HTML5 Canvas Chart (Zero Library Eksternal):**
   - Mendukung **2 tab tampilan:**
     - **Tab 1 — Suhu (°C) & Threshold:** Kurva garis cyan smooth + area gradient transparan + 2 garis putus-putus horizontal untuk ambang `WARN (32 °C)` dan `ALARM (38 °C)`, serta penanda titik vertikal saat terjadi *event* `DOOR_OPEN` atau `FLUSH` (recovery).
     - **Tab 2 — RF RSSI (dBm) & ACK RTT (ms):** Memudahkan presentasi performa jaringan saat uji jarak maupun saat perintah dikirim berulang.
   - **Hover Crosshair Tooltip:** Mengarahkan kursor ke titik manapun menampilkan timestamp, `seq`, suhu, RSSI, dan status pada titik itu.
   - **Tombol `Export PNG`:** Langsung menyimpan kanvas grafik saat ini menjadi gambar `.png` dari browser.

4. **Zona 3 Kanan — Two-Way Command Control Deck & ACK Telemetry:**
   - **Visual LED Sync:** Menampilkan simulasi indikator LED merah menyala/mati sesuai status aktual `led` dari telemetri terakhir (bukan asumsi lokal semata!).
   - **State Pending Indicator:** Saat tombol `LED=1` diklik, tombol masuk ke state *awaiting ACK* (`Mengirim...`) sampai broker mengembalikan topik `/ack`, lalu menampilkan kartu **Last ACK Telemetry** lengkap dengan nilai `RTT (ms)`, rata-rata RTT, dan jitter (`mean_abs_diff`).
   - **Interval Switcher & Quick Commands:** Tombol preset `500 ms`, `1000 ms`, `2000 ms`, `5000 ms` + input kustom (`500..60000 ms`), plus `PING` (`PONG` test) dan `FLUSH` (paksa flush LittleFS).

5. **Zona 4 — Live Packet Stream & Raw JSON Inspector Drawer:**
   - Maksimal menjaga 200 baris terakhir di DOM browser agar tetap ringan dan bebas *lag* saat demo 30 menit (seluruh riwayat tetap ditulis lengkap ke CSV).
   - **Filter Chips dengan Counter Real-Time:** `All`, `Telemetry`, `ACK`, `Status/LWT`, dan `Anomalies` (menggabungkan `sequence_gap`, `duplicate_seq`, `out_of_order`, `malformed_json`, `schema_error`).
   - **Click-to-Inspect:** Mengklik baris mana pun memunculkan panel samping/bawah berisi payload JSON terformat rapi (`JSON.stringify(..., null, 2)`), topik MQTT asal, serta detail alasan anomali jika baris tersebut adalah error.

---

## 5. Arsitektur Teknis (`PROJECT/scripts/web_dashboard.py`)

```text
[ESP32 / Simulator] <--MQTT (TLS :8883 / Plain :1883)--> [Mosquitto Broker]
                                                                ^
                                                                | (paho-mqtt + CSV Logger)
                                                                v
[Browser http://localhost:8050] <---SSE (/api/stream)--- [web_dashboard.py]
                                ---POST /api/command---> (ThreadingHTTPServer)
```

- **Backend Python (`web_dashboard.py`):**
  - Menggunakan modul logika validasi & CSV writer yang kompatibel penuh dengan `recovery_monitor.py` (sehingga file CSV dari dashboard dapat langsung dianalisis oleh `analyze_results.py`).
  - Menyajikan **Server-Sent Events (`GET /api/stream`)** untuk push data real-time latensi sub-milidetik ke browser (jauh lebih responsif dibanding polling interval HTTP).
  - Endpoint `GET /api/snapshot` mengembalikan riwayat ringkas (`last 120 telemetry points`, `last 50 events`, statistik RTT/jitter, status koneksi) ketika browser baru dibuka atau di-refresh.
  - Endpoint `POST /api/command` menerima JSON `{ "node": "SERVER01", "command": "LED=1" }`, mencatat `pending_commands[(node, command)] = time.time()`, dan mem-publish ke `pens/ama/resilient/<NODE>/command` dengan `qos=1`.
  - Parameter CLI identik dengan `recovery_monitor.py`: `--host`, `--port`, `--tls`, `--cafile`, `--username`, `--password`, `--output`, plus `--web-host` (default `127.0.0.1`) dan `--web-port` (default `8050`).
- **Kesesuaian Keamanan & Aturan Proyek:**
  - Tidak pernah membundel password sensitif di frontend HTML/JS (semua kredensial MQTT tetap berada di sisi Python backend).
  - Tidak menggunakan `ssl.CERT_NONE` / `setInsecure()` saat mode `--tls` aktif; tetap memverifikasi `ca.crt`.
  - Mendukung dijalankan berdampingan maupun menggantikan `recovery_monitor.py` selama live demo Minggu 17.

---

## 6. Checklist Konfirmasi Sebelum Implementasi Kode

Silakan tinjau rancangan di atas dan beri tahu jika ada yang ingin Anda ubah sebelum saya tulis kode `PROJECT/scripts/web_dashboard.py`:
1. Apakah layout **4-zona Bento Grid** (Top Bar → 4 KPI Cards → Grafik Kiri & Control Deck Kanan → Live Event Stream Bawah) sudah sesuai selera Anda?
2. Apakah **tema Dark NOC dengan toggle Light Mode** dan palet Emerald/Cyan/Amber/Rose sudah cocok?
3. Apakah ada metrik atau tombol kontrol tambahan yang ingin ditampilkan di dashboard saat demo?
