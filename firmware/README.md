# Firmware Node Telemetri Ruang Server (PlatformIO + Wokwi)

Proyek ini mengimplementasikan node telemetri ESP32 terenkripsi (MQTT over TLS), Topic ACL, *Store-and-Forward* (LittleFS), *Exponential Backoff*, persistensi konfigurasi (`Preferences`), dan Web OTA dalam satu struktur proyek PlatformIO.

## Struktur Folder `PROJECT/` (Sesuai Minggu 14)

- `firmware/` — Proyek PlatformIO & konfigurasi simulasi Wokwi (`platformio.ini`, `wokwi.toml`, `diagram.json`, `include/config.h`, `src/main.cpp`)
- `server/` — Konfigurasi Mosquitto TLS & ACL (tahap berikutnya)
- `scripts/` — Monitor Python, logger CSV, & simulator uji (tahap berikutnya)
- `docs/` — Diagram arsitektur, skema JSON, catatan design review
- `logs/` — Log serial & CSV hasil pengujian
- `captures/` — File `.pcapng` Wireshark (port 1883 vs 8883)
- `test_results/` — Grafik & tabel hasil pengujian

## Prasyarat di VS Code

1. Ekstensi **PlatformIO IDE** (`platformio.platformio-ide`)
2. Ekstensi **Wokwi Simulator** (`wokwi.wokwi-vscode`)

## Cara Build & Menjalankan Simulasi Software (Wokwi)

1. Buka folder `PROJECT/firmware` di VS Code (atau buka workspace root lalu pilih proyek PlatformIO `PROJECT/firmware`).
2. Build firmware environment simulasi melalui terminal PlatformIO / VS Code:
   ```powershell
   pio run -e esp32_sim
   ```
3. Tekan `F1` di VS Code lalu pilih **Wokwi: Start Simulator** (pastikan `wokwi.toml` dan `diagram.json` ada di `PROJECT/firmware`).
4. Pada tampilan Wokwi:
   - Putar **Potentiometer (`pot1`, GPIO34)** untuk mengubah nilai ADC & simulasi suhu (`temp_c`).
   - Tekan **Push Button (`btn1`, GPIO27)** untuk menyimulasikan status pintu (`door = 1`).
   - Amati **LED Merah (`led1`, GPIO25)** menyala/padam saat diberi perintah `LED=1` / `LED=0`.

## Perintah Serial Monitor untuk Uji & Fault Injection (Baud 115200)

Ketik perintah berikut di Serial Monitor (akhiri dengan Enter `\r`/`\n`, atau gunakan tanda `;` di akhir perintah seperti `STATUS;`, `LED=1;`, `FAULT_NET=1;` apabila tombol Enter pada `Wokwi Terminal` di VS Code tidak merespons; tekan `ESC` untuk membatalkan ketikan):

| Perintah | Fungsi |
|---|---|
| `STATUS` | Menampilkan ringkasan state Wi-Fi/MQTT, IP, RSSI, `boot_count`, `interval_ms`, `buffered`, `dropped`, `free_heap` |
| `LED=1` / `LED=0` | Menyalakan / mematikan LED indikator pada GPIO25 |
| `INTERVAL=1000` | Mengubah interval sampling (`500..60000` ms) dan menyimpannya ke `Preferences` |
| `PING` | Menguji respons ACK (`status: PONG`) |
| `FAULT_NET=1` | Memutus koneksi MQTT secara simulasi untuk menguji buffering LittleFS & exponential backoff |
| `FAULT_NET=0` | Memulihkan koneksi sehingga node melakukan reconnect dan `flushBuffer()` otomatis |
| `FLUSH` | Memicu percobaan reconnect/flush segera |
| `REBOOT` | Memanggil `ESP.restart()` untuk memverifikasi persistensi `boot_count` & `interval` di NVS |

## Beralih ke Hardware Fisik ESP32

1. Buka `include/config.h`:
   - Ganti placeholder `WIFI_SSID` dan `WIFI_PASSWORD` dengan kredensial Wi-Fi perangkat.
   - Isi `MQTT_HOST` dengan hostname atau alamat IP broker, serta `MQTT_USER` dan `MQTT_PASSWORD` dengan akun yang sudah dikonfigurasi pada broker.
   - Ganti `OTA_USERNAME` dan `OTA_PASSWORD` dengan kredensial OTA yang unik.
   - Untuk mode TLS, tempelkan sertifikat Root CA broker pada `ROOT_CA`.
2. Build & upload sesuai target perbandingan:
   - Mode Plain (port `1883`, pembanding overhead Wireshark):
     ```powershell
     pio run -e esp32_hw_plain -t upload
     ```
   - Mode TLS (port `8883`, target utama proyek):
     ```powershell
     pio run -e esp32_hw_tls -t upload
     ```
3. **Catatan Partisi OTA:** Environment hardware memakai `min_spiffs.csv` (2 slot OTA 1.9 MB + 190 KB LittleFS) karena kombinasi `WiFiClientSecure` + `WebServer` + `LittleFS` berukuran besar dan *Huge APP* tidak menyediakan slot OTA.
