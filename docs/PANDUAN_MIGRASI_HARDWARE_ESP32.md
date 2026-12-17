# Panduan Step-by-Step Migrasi ke Hardware ESP32 Fisik

Dokumen ini memandu pemindahan sistem yang sudah teruji secara software (Wokwi + Mosquitto lokal) ke board **ESP32 DevKit fisik** untuk mengambil data lapangan Minggu 16 (Wireshark WLAN, variasi jarak/RSSI, fault injection fisik, dan Web OTA) hingga Demo Minggu 17.

---

## Tahap 1 — Wiring Hardware & Pemeriksaan Keselamatan

Rakit komponen di breadboard sesuai **Gambar 1** dokumen proyek (`Modul_Proyek_Ruang_Server_Final_v3.docx`) dan **Gambar 3.1/6.1** Buku Praktikum:

| Komponen / Pin Asal | Pin Tujuan ESP32 | Keterangan |
|---|---|---|
| Potensiometer 10 kΩ kaki luar 1 | `3V3` | Catu positif 3,3 V (**jangan hubungkan ke 5V/VIN** karena ADC ESP32 maksimum 3,3 V) |
| Potensiometer 10 kΩ kaki luar 2 | `GND` | Referensi ground |
| Potensiometer kaki tengah (wiper) | `GPIO34` | Input ADC1 simulasi suhu (tetap bekerja saat Wi-Fi aktif) |
| Push button kaki 1 | `GPIO27` | Input `INPUT_PULLUP` simulasi sensor pintu |
| Push button kaki 2 | `GND` | Aktif `LOW` saat ditekan |
| `GPIO25` | Anoda LED (+) via resistor `220–330 Ω` | Output indikator bahaya / aktuator |
| Katoda LED (-) | `GND` | Ground bersama |

**Pemeriksaan keselamatan sebelum colok USB:**
- Pastikan `3V3` dan `GND` tidak terhubung langsung (short).
- Pastikan arah kaki LED benar dan memakai resistor seri `220–330 Ω`.
- Tutup Serial Monitor Arduino/PlatformIO sebelum menjalankan script Python pada port COM yang sama (meskipun monitor proyek ini memakai MQTT via Wi-Fi, aturan ini berlaku jika Anda membaca log serial dengan Python).

---

## Tahap 2 — Persiapan Laptop Server (IPv4, Sertifikat SAN, Firewall, Mosquitto)

1. Hubungkan **laptop server** dan (nanti) **ESP32** ke **Access Point / Hotspot Wi-Fi 2,4 GHz yang sama**.
   *(Catatan: ESP32 klasik hanya mendukung Wi-Fi **2,4 GHz**, tidak bisa terhubung ke jaringan 5 GHz-only.)*
2. Cek alamat IPv4 Wi-Fi laptop di PowerShell:
   ```powershell
   ipconfig
   ```
   Catat alamat `IPv4 Address` pada adapter `Wireless LAN adapter Wi-Fi` (misalnya `192.168.1.100`).
3. Isi environment variable password broker di PowerShell yang sama:
   ```powershell
   $env:MQTT_NODE_PASSWORD = Read-Host "Password akun ama_node"
   $env:MQTT_OPERATOR_PASSWORD = Read-Host "Password akun ama_operator"
   $env:MQTT_GUEST_PASSWORD = Read-Host "Password akun guest_user"
   ```
4. Regenerasi sertifikat TLS agar IPv4 Wi-Fi laptop saat ini pasti terdaftar di **SAN `server.crt`**:
   ```powershell
   cd "D:\Kuliah\Semester 7\Workshop Aplikasi Mikroprosesor dan Antar Muka"
   python PROJECT\server\setup_server.py --ip 192.168.1.100
   ```
   *(Ganti `192.168.1.100` dengan IP laptop Anda.)*
5. Hentikan service bawaan Windows Mosquitto (bila aktif) dan jalankan broker proyek dari PowerShell Administrator:
   ```powershell
   net stop mosquitto
   & "C:\Program Files\mosquitto\mosquitto.exe" -v -c PROJECT\server\mosquitto_project.conf
   ```
6. Jika **Windows Firewall** memunculkan pop-up izin jaringan untuk `mosquitto.exe`, centang **Private networks** saja (jangan centang Public). Pastikan juga port `1883` dan `8883` tidak diblokir firewall pada profil Private.

---

## Tahap 3 — Konfigurasi Firmware (`PROJECT/firmware/include/config.h`)

1. Buka [root_ca_snippet.h](file:///d:/Kuliah/Semester%207/Workshop%20Aplikasi%20Mikroprosesor%20dan%20Antar%20Muka/PROJECT/server/certs/root_ca_snippet.h) dan salin seluruh isi blok `ROOT_CA`.
2. Buka [config.h](file:///d:/Kuliah/Semester%207/Workshop%20Aplikasi%20Mikroprosesor%20dan%20Antar%20Muka/PROJECT/firmware/include/config.h), lalu sesuaikan **bagian `#else` (`USE_WOKWI_SIM == 0`)** dan bagian **OTA / `ROOT_CA`**:
   - `WIFI_SSID` & `WIFI_PASSWORD` → SSID dan password Wi-Fi 2,4 GHz yang sama dengan laptop server.
   - `MQTT_HOST` → IPv4 laptop server (misal `"192.168.1.100"`).
   - `MQTT_USER` → `"ama_node"`
   - `MQTT_PASSWORD` → isi secara lokal dengan password akun node yang sama dengan nilai environment variable `MQTT_NODE_PASSWORD`.
   - `OTA_USERNAME` & `OTA_PASSWORD` → isi password kuat milik kelompok (bukan default).
   - `ROOT_CA` → tempel sertifikat Root CA dari `root_ca_snippet.h` (pastikan **tidak** menggunakan `setInsecure()`).

---

## Tahap 4 — Build, Flash via USB, & Uji Perbandingan Plain vs TLS

Environment hardware pada [platformio.ini](file:///d:/Kuliah/Semester%207/Workshop%20Aplikasi%20Mikroprosesor%20dan%20Antar%20Muka/PROJECT/firmware/platformio.ini) sudah memakai **`min_spiffs.csv`** (2 slot OTA 1.9 MB + 190 KB LittleFS) — jangan ubah ke `huge_app.csv` karena Huge APP tidak memiliki slot OTA.

### A. Uji Pembanding Mode Plain (Port 1883 — Untuk Data Wireshark Poin 9)
1. Colokkan ESP32 via kabel USB yang stabil, lalu build & upload:
   ```powershell
   cd "D:\Kuliah\Semester 7\Workshop Aplikasi Mikroprosesor dan Antar Muka\PROJECT\firmware"
   pio run -e esp32_hw_plain -t upload
   pio device monitor -b 115200
   ```
2. Pastikan Serial Monitor menampilkan `LittleFS mounted successfully`, `STATE Wi-Fi connected IP=...`, `STATE MQTT online`, dan `PUBLISH live seq=...`.
3. Buka **Wireshark** pada **adapter Wi-Fi laptop** dengan filter:
   ```text
   tcp.port == 1883
   ```
   Rekam minimal 20–50 paket, verifikasi payload JSON terbaca *plain text*, lalu simpan ke `PROJECT\captures\hw_plain_1883.pcapng`.

### B. Uji Target Utama Mode TLS (Port 8883)
1. Tutup `pio device monitor` (`Ctrl+C`), lalu build & upload environment TLS:
   ```powershell
   pio run -e esp32_hw_tls -t upload
   pio device monitor -b 115200
   ```
2. Pastikan ESP32 terhubung ke `MQTT_PORT = 8883` (`STATE MQTT online`), dan catat **IP ESP32** yang dicetak (`OTA URL: http://<IP_ESP32>/`).
3. Jalankan monitor Python di terminal lain (dari root workspace):
   ```powershell
   cd "D:\Kuliah\Semester 7\Workshop Aplikasi Mikroprosesor dan Antar Muka"
   python PROJECT\scripts\recovery_monitor.py --host 127.0.0.1 --port 8883 --tls --cafile PROJECT\server\certs\ca.crt --username ama_operator --output PROJECT\logs\hw_tls_baseline.csv
   ```
4. Capture di **Wireshark** (adapter Wi-Fi, filter `tcp.port == 8883`), pastikan paket payload bertipe `Application Data` tidak terbaca, lalu simpan ke `PROJECT\captures\hw_tls_8883.pcapng`.
5. Uji command dua arah dari terminal `recovery_monitor.py`: ketik `SERVER01 LED=1`, `SERVER01 LED=0`, dan `SERVER01 PING` — pastikan LED fisik pada `GPIO25` menyala/padam dan `ack_rtt_ms` tercatat.

---

## Tahap 5 — Pengujian Web OTA via Browser

1. Pastikan laptop dan ESP32 berada di jaringan Wi-Fi yang sama.
2. Buka browser ke `http://<IP_ESP32>/` (atau `http://ama-ruangserver.local/` jika mDNS didukung jaringan).
3. **Uji Akses Tanpa Login:** Klik *Cancel* pada prompt login → pastikan akses ditolak (HTTP `401 Unauthorized`).
4. **Login Sah:** Masukkan `OTA_USERNAME` & `OTA_PASSWORD` → pastikan halaman **ESP32 Firmware Update** muncul.
5. **Uji Negatif (File Invalid):** Coba unggah file teks biasa (mis. `.txt` yang diganti ekstensi atau file acak) atau batalkan upload di tengah jalan → pastikan merespons `UPDATE FAILED` dan firmware lama tetap berjalan.
6. **Uji Positif (Firmware Baru `.bin`):**
   - Pada `platformio.ini` (environment `esp32_hw_tls`), ubah `FIRMWARE_VERSION` dari `\"1.0.0-tls\"` menjadi `\"1.0.1-tls\"`.
   - Build saja **tanpa kabel upload** (`pio run -e esp32_hw_tls`).
   - File binary hasil build berada di:
     ```text
     PROJECT\firmware\.pio\build\esp32_hw_tls\firmware.bin
     ```
   - Pilih file `.bin` tersebut di halaman Web OTA → klik **Upload firmware** → **jangan cabut daya** → tunggu pesan **`UPDATE OK; ESP32 akan restart`**.
   - Verifikasi di Serial Monitor dan `recovery_monitor.py` bahwa ESP32 boot ulang mandiri dengan `"version":"1.0.1-tls"`, nilai `boot_count` bertambah, `INTERVAL` di NVS tetap terjaga, dan telemetri TLS kembali online.

---

## Tahap 6 — Pengambilan Data Lapangan (Minggu 16)

1. **Variasi Jarak / Penghalang (3 Posisi, ≥ 50 paket per posisi):**
   - **Dekat (LOS ±1–2 m):** rekam ke `PROJECT\logs\hw_near.csv`
   - **Sedang (1 tembok ±5 m):** rekam ke `PROJECT\logs\hw_middle.csv`
   - **Jauh (terhalang ±10 m):** rekam ke `PROJECT\logs\hw_far.csv`
2. **Variasi Interval:** kirim `SERVER01 INTERVAL=500`, `1000`, `2000` (masing-masing ≥ 50 paket) dan catat kestabilan rate & `free_heap`.
3. **Fault Injection Fisik:**
   - **Broker mati (30–60 detik):** hentikan `mosquitto.exe` (`Ctrl+C`), putar potensiometer & tekan tombol fisik beberapa kali, nyalakan lagi Mosquitto, catat `buffered`, `MQTT recovery`, dan `Flush duration`.
   - **Wi-Fi / AP mati (45–60 detik):** matikan hotspot/router, amati kenaikan backoff di Serial Monitor (`1s → 2s → 4s → ...`), aktifkan kembali AP, catat `Wi-Fi recovery` vs `MQTT recovery`.
   - **Cabut daya ESP32 mendadak:** tunggu > 30–45 detik (> keep-alive `30 s`) hingga monitor mencatat status `"offline"` dari **Last Will**, lalu nyalakan lagi untuk cek `boot_count` naik dan `INTERVAL` tetap tersimpan.
   - **Uji CA Rusak & ACL:** ubah 1 karakter pada `ROOT_CA` di `config.h` (uji sementara lalu kembalikan) untuk mencatat gagal TLS handshake pada ESP32 fisik, serta jalankan `python PROJECT\scripts\test_security_suite.py` jika belum disimpan bersama log lapangan.
4. **Analisis & Grafik Otomatis:**
   ```powershell
   python PROJECT\scripts\analyze_results.py PROJECT\logs\hw_near.csv --output-prefix PROJECT\test_results\hw_near
   python PROJECT\scripts\analyze_results.py PROJECT\logs\hw_middle.csv --output-prefix PROJECT\test_results\hw_middle
   python PROJECT\scripts\analyze_results.py PROJECT\logs\hw_far.csv --output-prefix PROJECT\test_results\hw_far
   ```

---

## Tahap 7 — Checklist Folder Bukti (Minggu 17) & Troubleshooting Cepat

### Checklist Folder Bukti `PROJECT/`
- `logs/`: `hw_tls_baseline.csv`, `hw_near.csv`, `hw_middle.csv`, `hw_far.csv`, log serial backoff & OTA.
- `captures/`: `plain_vs_tls_loopback.pcapng`, `hw_plain_1883.pcapng`, `hw_tls_8883.pcapng`.
- `test_results/`: `security_test_report.txt`, ringkasan `*_summary.txt`, grafik `*_telemetry.png`, screenshot Wireshark, screenshot halaman OTA, dan foto rangkaian/posisi pengukuran.
- `docs/`: `DESIGN_REVIEW_DAN_POIN_9.md`, `PANDUAN_MIGRASI_HARDWARE_ESP32.md`.

### Troubleshooting Cepat Hardware
| Gejala | Penyebab Umum | Tindakan |
|---|---|---|
| `Wi-Fi belum terhubung` terus | Hotspot memakai frekuensi 5 GHz atau SSID/password salah | Aktifkan mode **2,4 GHz** pada hotspot/AP dan periksa `config.h`. |
| `STATE MQTT failed code=-2` pada port `8883` | IP laptop berubah / firewall blokir `8883` / `server.crt` SAN tidak memuat IP baru | Cek `ipconfig`, jalankan ulang `setup_server.py --ip <IP_BARU>`, salin `ROOT_CA` baru ke `config.h`, cek firewall Private. |
| Handshake TLS gagal padahal `ROOT_CA` benar | Jam sistem ESP32 belum sinkron NTP atau sertifikat belum/sudah lewat masa berlaku | Pastikan hotspot punya akses NTP (atau jaringan lokal mengizinkan NTP) dan cek tanggal laptop saat generate cert. |
| `LittleFS gagal diinisialisasi` / OTA gagal mulai | Partition scheme salah (misal memakai `huge_app.csv`) | Pastikan `platformio.ini` memakai `min_spiffs.csv` lalu flash ulang via USB sekali. |
| Halaman OTA tidak bisa dibuka di browser | Laptop & ESP32 beda subnet atau mDNS `.local` diblokir | Akses langsung `http://<IP_ESP32>/` dari log Serial Monitor. |
