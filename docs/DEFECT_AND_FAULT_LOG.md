# Log Defect (Before vs After), Fault Injection, Integration Test 30 Menit & Repeatability

Dokumen ini memenuhi kewajiban pencatatan pada **Minggu 15–17 (Halaman 98–99 Buku Praktikum)**:
- **Minggu 15 Poin 3:** Integration test end-to-end minimal 30 menit dan pencatatan seluruh defect.
- **Minggu 16 Poin 5:** Fault injection satu per satu dengan **5 kolom wajib** (waktu mulai, waktu deteksi, respons sistem, jumlah data yang terpengaruh, waktu pemulihan).
- **Minggu 16 Poin 6:** Perbaikan defect **tanpa menghapus log kegagalan awal** (bukti *before* dan *after* wajib ditampilkan).
- **Pengujian Proyek #9:** Uji *repeatability* oleh penguji lain.

> [!IMPORTANT]
> **Aturan Integritas Data:** Jangan pernah menghapus file CSV/log kegagalan awal saat memperbaiki bug. Simpan log awal apa adanya di `PROJECT/logs/` atau kutip langsung di tabel Bagian 1 sebagai bukti perbandingan *before vs after*.

---

## 1. Log Defect Sebelum & Sesudah Perbaikan (Minggu 16 Poin 6)

| ID | Tahap | Gejala & Log Kegagalan Awal (*Before Fix*) | Akar Penyebab | Tindakan Perbaikan | Bukti Sesudah Perbaikan (*After Fix*) | Status |
|---|---|---|---|---|---|---|
| **DEF-01** | Tahap Software (Wokwi) | LittleFS gagal mount saat simulasi: `E (332) esp_littlefs: partition "spiffs" could not be found` | `wokwi.toml` sebelumnya hanya menunjuk `firmware.bin` aplikasi, sehingga Wokwi memakai tabel partisi default tanpa partisi `spiffs`. | Tambahkan `merge_firmware.py` (`esptool merge_bin` menggabungkan bootloader, `partitions.bin`, `boot_app0.bin`, dan `firmware.bin`) lalu arahkan `wokwi.toml` ke `firmware.merged.bin`. | Boot log Wokwi menampilkan `LittleFS mounted successfully` serta `BUFFER stored` & `BUFFER flushed` berfungsi penuh. | **Closed (Software)** |
| **DEF-02** | Tahap Software (Wokwi) | VFS spam berulang di Serial Monitor setiap tick: `[E][vfs_api.cpp:105] open(): /littlefs/telemetry.log does not exist` dan `remove(): /telemetry.tmp does not exists`. | `LittleFS.exists()` memanggil `open("r")` yang mencetak log error VFS, dan `flushBuffer()`/`rotateBufferIfNeeded()` tetap memanggil `open()`/`remove()` saat tidak perlu. | Tambahkan `bufferFileExists()` berbasis scan direktori `/` di `main.cpp`, guard `bufferedMessages == 0`, serta `nextFlushAttemptMs`. | Serial Monitor bersih tanpa `[E][vfs_api.cpp]` saat buffer kosong maupun setelah `BUFFER flushed ... remaining=0`. | **Closed (Software)** |
| **DEF-03** | Tahap Software (Monitor) | Pesan retained `"online"`/`"offline"` pada topik `/status` dan JSON rusak tercatat salah klasifikasi: `schema_error:Expecting value: line 1 column 1` atau `raw:...`; serta paket `duplicate_seq`/`out_of_order` tercampur ke `sequence_gap`. | Pada `recovery_monitor.py`, `except ValueError` menangkap `json.JSONDecodeError` (subclass `ValueError`) lebih dulu; kondisi `seq != previous + 1` tidak membedakan duplikat vs urut balik. | Pindahkan `except json.JSONDecodeError` sebelum `ValueError`, klasifikasikan `status:online/offline`, `malformed_json`, `duplicate_seq`, `out_of_order`, `sequence_gap`, dan `telemetry:reboot`, serta tambahkan `status` & `err` di payload `/telemetry`. | Terverifikasi pada [packet_integrity_report.txt](file:///d:/Kuliah/Semester%207/Workshop%20Aplikasi%20Mikroprosesor%20dan%20Antar%20Muka/PROJECT/test_results/packet_integrity_report.txt) dan pengujian live Wokwi (`status` tercatat benar). | **Closed (Software)** |
| **DEF-04** | Tahap Software (Wokwi) | `FAULT_NET=1` tidak menampilkan jadwal exponential backoff MQTT (`1000→2000→4000→...`) atau menyebabkan log Wi-Fi putus palsu. | Simulasi fault sebelumnya memutus Wi-Fi atau langsung melewati percobaan koneksi MQTT. | Modifikasi `attemptMqtt()` di `main.cpp` agar saat `faultNetActive` tetap menjaga Wi-Fi dan menjalankan `scheduleMqttRetry()` sesuai backoff riil (`1s → 2s → 4s → 8s → 16s → 30s`). | Log Wokwi terukur: `backoff=1000 -> 2000 -> 4000 -> 8000 -> 16000 ms`, `BUFFER stored seq=89..100` (12 pesan), lalu setelah `FAULT_NET=0` pulih (`recovery_ms=24605`) & `BUFFER flushed count=12 duration_ms=493`. | **Closed (Software)** |
| **DEF-05** | Integration 30 Menit / Hardware | *(Isi gejala & nama file log kegagalan awal — JANGAN DIHAPUS)* | *(Isi akar penyebab)* | *(Isi perbaikan kode/konfigurasi)* | *(Isi hasil uji ulang setelah perbaikan)* | **Pending** |
| **DEF-06** | Field Test Hardware | *(Isi gejala & nama file log kegagalan awal — JANGAN DIHAPUS)* | *(Isi akar penyebab)* | *(Isi perbaikan kode/konfigurasi)* | *(Isi hasil uji ulang setelah perbaikan)* | **Pending** |
| **DEF-07** | Web OTA / TLS Hardware | *(Isi gejala & nama file log kegagalan awal — JANGAN DIHAPUS)* | *(Isi akar penyebab)* | *(Isi perbaikan kode/konfigurasi)* | *(Isi hasil uji ulang setelah perbaikan)* | **Pending** |

---

## 2. Log Fault Injection — 5 Kolom Wajib (Minggu 16 Poin 5)

### A. Hasil Terverifikasi di Tahap Software / Simulasi

| ID | Skenario Gangguan | Waktu Mulai | Waktu Deteksi | Respons Sistem | Jumlah Data Terpengaruh | Waktu Pemulihan | Bukti | Status |
|---|---|---|---|---|---|---|---|---|
| **FI-SIM-01** | Simulasi putus jaringan MQTT (`FAULT_NET=1` → `FAULT_NET=0` di Wokwi) | Saat `seq=88` (`FAULT_NET=1`) | Segera pada siklus connect berikutnya (`STATE MQTT failed code=-2 (simulated_fault)`) | Menjalankan *exponential backoff* (`1s → 2s → 4s → 8s → 16s`) tanpa *hang* + menyimpan 12 paket ke LittleFS (`BUFFER stored seq=89..100`). | 12 pesan (`seq=89..100`) tertunda di buffer; **0 pesan hilang**. | `recovery_ms = 24605 ms` hingga MQTT online + `flush = 493 ms` (12 pesan terkirim penuh, dilanjutkan `seq=101`). | Log Serial Wokwi user | **Lulus (Simulasi Software)** |
| **FI-SEC-01** | Sertifikat CA invalid (`ca_invalid.crt` ke broker TLS `:8883`) | Skenario 2 `test_security_suite.py` | Saat TLS handshake (< 1 s) | Koneksi diputus paksa oleh verifikasi sertifikat (`SSLError: CERTIFICATE_VERIFY_FAILED`). | 0 data sah bocor/diterima broker | Tidak berlaku (akses ilegal tetap diblokir permanen). | [security_test_report.txt](file:///d:/Kuliah/Semester%207/Workshop%20Aplikasi%20Mikroprosesor%20dan%20Antar%20Muka/PROJECT/test_results/security_test_report.txt) | **Lulus (Software TLS)** |
| **FI-SEC-02** | Autentikasi username/password salah ke broker TLS | Skenario 3 `test_security_suite.py` | Saat packet `CONNECT` diterima Mosquitto | Broker mengirim `CONNACK` penolakan (`Not authorized`) dan memutus klien. | 0 data diterima | Tidak berlaku (akses ilegal tetap diblokir). | [security_test_report.txt](file:///d:/Kuliah/Semester%207/Workshop%20Aplikasi%20Mikroprosesor%20dan%20Antar%20Muka/PROJECT/test_results/security_test_report.txt) | **Lulus (Software TLS)** |
| **FI-SEC-03** | Pelanggaran Topic ACL (`guest_user` → `telemetry`, `ama_node` → `command`) | Skenario 4 & 5 `test_security_suite.py` | Saat packet `PUBLISH` dievaluasi broker | Mosquitto menolak publish (`Denied PUBLISH rc135`), payload `delivered_to_operator=False`. | 0 pesan tidak sah masuk ke subscriber | Tidak berlaku (ACL memblokir instan). | [security_test_report.txt](file:///d:/Kuliah/Semester%207/Workshop%20Aplikasi%20Mikroprosesor%20dan%20Antar%20Muka/PROJECT/test_results/security_test_report.txt) | **Lulus (Software TLS)** |
| **FI-INT-01** | Injeksi paket anomali (`duplicate`, `gap`, `out_of_order`, `malformed_json`, `schema_error`, `reboot`) | `test_packet_integrity.py` | Segera saat pesan diterima `recovery_monitor.py` | Masing-masing anomali terklasifikasi akurat di CSV (`duplicate_seq:2`, `sequence_gap:2->5`, `out_of_order:5->3`, `malformed_json`, `schema_error:*`, `telemetry:reboot`). | 7/7 kasus terdeteksi tanpa mematikan monitor | Otomatis lanjut pada paket valid berikutnya (`0 crash`). | [packet_integrity_report.txt](file:///d:/Kuliah/Semester%207/Workshop%20Aplikasi%20Mikroprosesor%20dan%20Antar%20Muka/PROJECT/test_results/packet_integrity_report.txt) | **Lulus (Software)** |

### B. Skenario Fault Injection Fisik ESP32 (Diisi Saat Uji Hardware Minggu 16)

| ID | Skenario Gangguan Fisik | Waktu Mulai | Waktu Deteksi | Respons Sistem | Jumlah Data Terpengaruh | Waktu Pemulihan | Bukti CSV / Foto / Log | Status |
|---|---|---|---|---|---|---|---|---|
| **FI-HW-01** | **Broker Mosquitto dimatikan (45–60 detik)** | *(hh:mm:ss)* | *(detik / timestamp)* | *(cek `BUFFER stored` & `backoff`)* | *(__ pesan buffered, __ hilang)* | *(__ ms reconnect + __ ms flush)* | `PROJECT/logs/fi_hw_broker.csv` | **Menunggu Hardware** |
| **FI-HW-02** | **Wi-Fi / Hotspot AP dimatikan (60 detik)** | *(hh:mm:ss)* | *(detik / timestamp)* | *(cek `Wi-Fi connecting` backoff & `BUFFER stored`)* | *(__ pesan buffered, __ hilang)* | *(Wi-Fi __ ms + MQTT __ ms + Flush __ ms)* | `PROJECT/logs/fi_hw_wifi.csv` | **Menunggu Hardware** |
| **FI-HW-03** | **Cabut daya / Reset ESP32 mendadak** | *(hh:mm:ss)* | *(cek waktu `status:offline` LWT)* | *(Last Will `"offline"`, `boot_count` naik, `INTERVAL` NVS bertahan)* | *(cek `telemetry:reboot` & gap)* | *(__ ms hingga `status:online`)* | `PROJECT/logs/fi_hw_power.csv` | **Menunggu Hardware** |
| **FI-HW-04** | **CA Certificate rusak 1 karakter di ESP32 (`esp32_hw_tls`)** | *(hh:mm:ss)* | *(saat handshake TLS)* | *(handshake gagal, tidak ada data bocor/terkirim)* | *(0 pesan terkirim)* | *(Perlu flash `ROOT_CA` valid)* | Log Serial + log Mosquitto | **Menunggu Hardware** |
| **FI-HW-05** | **Web OTA negatif (tanpa login & unggah file non-`.bin`)** | *(hh:mm:ss)* | *(saat request HTTP `:80`)* | *(HTTP 401 Unauthorized; file invalid ditolak `UPDATE FAILED`)* | *(Firmware tidak korup, telemetri tetap jalan)* | *(Instan / node tetap stabil)* | Screenshot browser + Serial | **Menunggu Hardware** |
| **FI-HW-06** | **Web OTA positif (unggah `.bin` versi baru `1.0.1-tls`)** | *(hh:mm:ss)* | *(saat upload selesai)* | *(`UPDATE OK`, ESP32 restart mandiri ke slot OTA baru, `version` berubah)* | *(Hanya jeda reboot ~__ dtk)* | *(__ s hingga online versi baru)* | Screenshot + CSV `version` | **Menunggu Hardware** |

---

## 3. Checklist Integration Test 30 Menit (Minggu 15 Poin 3)

| Parameter Pengujian | Target | Hasil Aktual *(Isi setelah dijalankan)* |
|---|---|---|
| Tanggal & Waktu Mulai – Selesai | ≥ 30 menit kontinu | *(hh:mm:ss – hh:mm:ss, durasi __ menit)* |
| Lingkungan / Mode Uji | ESP32 Fisik TLS (atau Wokwi Plain) | *(esp32_hw_tls / esp32_sim)* |
| Interval Sampling & Total Sampel | e.g., `2000 ms` → ±900 paket | *(__ paket diterima)* |
| `Sequence gap` / `Duplicate` / `Schema error` | `0` pada kondisi normal | *(gap: __, dup: __, schema: __)* |
| Stabilitas `free_heap` (awal vs menit ke-30) | Tidak ada *memory leak* | *(awal __ B → akhir __ B)* |
| File CSV & Grafik Ringkasan | Tersimpan utuh di `PROJECT/logs/` | `PROJECT/logs/integration_30m.csv` |
| Defect yang Ditemukan (jika ada) | Dicatat di Tabel 1 (`DEF-05..`) | *(Ada/Tidak — cantumkan ID)* |

---

## 4. Log Uji Repeatability (Pengujian Proyek #9)

> **Prosedur:** Satu penguji lain (rekan kelompok yang tidak men-setup pertama kali) mengulang **1 skenario** hanya dengan membaca `PROJECT/firmware/README.md`, `PROJECT/server/README.md`, dan `PROJECT/docs/PANDUAN_MIGRASI_HARDWARE_ESP32.md`.

| Atribut Uji Repeatability | Penguji 1 (Pembuat Awal) | Penguji 2 (Penguji Ulang) | Selisih / Evaluasi Konsistensi |
|---|---|---|---|
| Nama / NRP Penguji | *(isi)* | *(isi)* | — |
| Skenario yang Diulang | e.g., Normal TLS 100 paket + 1 command `LED=1` | Skenario sama | Prosedur identik? *(Ya/Tidak)* |
| File CSV Bukti | `PROJECT/logs/rep_p1.csv` | `PROJECT/logs/rep_p2.csv` | — |
| Message Rate (`msg/s`) | *(__ msg/s)* | *(__ msg/s)* | *(selisih __ %)* |
| ACK RTT Mean (`ms`) | *(__ ms)* | *(__ ms)* | *(selisih __ ms)* |
| Sequence Gap / Schema Error | *(__ / __)* | *(__ / __)* | *(Konsisten / Ada kendala)* |
| Catatan Perbaikan Panduan | — | *(Bagian panduan yang perlu diperjelas jika penguji 2 sempat bingung)* | — |
